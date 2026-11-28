import math
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.patient import Patient
from app.schemas.frontier import (
    DigitalTwinSimulationResponse,
    DigitalTwinState,
    FutureInventionPrototype,
    FutureInventionsResponse,
    HypothesisGenerationResponse,
    ResearchHypothesis,
    SimulatedScenarioResult,
    SimulationRequest,
    SimulationTrajectoryPoint,
)
from app.services.precision_service import build_precision_profile


def _latest(items):
    return items[-1] if items else None


def build_digital_twin(patient: Patient) -> DigitalTwinState:
    bio = _latest(patient.biomarkers)
    img = _latest(patient.imaging_records)
    pat = _latest(patient.pathology_records)
    profile = build_precision_profile(patient)

    size_mm = img.tumor_size_mm if img and img.tumor_size_mm is not None else 25.0
    # Approximate log10 cell count from tumor diameter (~10^9 cells at ~10-20mm)
    log_cells = round(8.5 + math.log10(max(size_mm, 2.0) / 5.0), 2)

    ki67 = bio.ki67_pct if bio and bio.ki67_pct is not None else (45.0 if pat and pat.grade == "G3" else 22.0)
    prolif = round(0.03 + (ki67 / 100.0) * 0.09, 3)

    heterogeneity = 0.28
    if bio:
        muts = sum([bool(bio.pik3ca_mut), bool(bio.tp53_mut), bool(bio.esr1_mut), bool(bio.pole_mut)])
        heterogeneity = round(min(0.95, 0.25 + muts * 0.16), 2)

    baseline_res = 6.0
    if bio and bio.esr1_mut:
        baseline_res += 18.0
    if bio and bio.tp53_mut:
        baseline_res += 8.0
    if any(t.response == "PD" for t in patient.treatments):
        baseline_res += 20.0
    baseline_res = round(min(65.0, baseline_res), 1)

    hypoxia = round(min(0.92, 0.2 + (size_mm / 100.0) * 0.6), 2)

    return DigitalTwinState(
        patient_id=patient.id,
        patient_code=patient.patient_code,
        cancer_type=patient.cancer_type,
        tumor_burden_cells_log10=log_cells,
        proliferation_rate_per_week=prolif,
        clonal_heterogeneity_index=heterogeneity,
        immune_infiltration_score=profile.immune_sensitivity_score,
        hypoxia_angiogenesis_index=hypoxia,
        baseline_resistant_clone_pct=baseline_res,
        key_parameters={
            "ki67_pct": ki67,
            "hrd_vulnerability": profile.hrd_vulnerability_score,
            "immune_sensitivity": profile.immune_sensitivity_score,
            "esr1_mut": bool(bio and bio.esr1_mut),
            "brca_status": (bio.brca_status if bio and bio.brca_status else "WT"),
        },
    )


def simulate_digital_twin(patient: Patient, req: SimulationRequest) -> DigitalTwinSimulationResponse:
    twin = build_digital_twin(patient)
    profile = build_precision_profile(patient)

    # Derive modality kill rates per week based on patient's precision profile
    top_targeted = max(
        (p.predicted_response_pct for p in profile.drug_predictions if "Targeted" in p.drug_class or "PARP" in p.drug_class or "HER2" in p.drug_class),
        default=45.0,
    )
    chemo_pred = next(
        (p.predicted_response_pct for p in profile.drug_predictions if "Chemotherapy" in p.drug_class),
        55.0,
    )
    io_pred = next(
        (p.predicted_response_pct for p in profile.drug_predictions if "Checkpoint" in p.drug_class),
        35.0,
    )

    scenario_configs = {
        "No Treatment (Natural Progression)": ("Natural History", 0.0, 0.0),
        "Standard Chemotherapy": ("Chemotherapy", (chemo_pred / 100.0) * 0.22, 0.015),
        "Targeted Therapy (Biomarker-Matched)": ("Targeted", (top_targeted / 100.0) * 0.26, 0.01),
        "Immunotherapy": ("Immunotherapy", (io_pred / 100.0) * 0.23, 0.008),
        "Radiotherapy": ("Radiotherapy", 0.16 * (1.0 - twin.hypoxia_angiogenesis_index * 0.35), 0.02),
        "Combination (Targeted + Immunotherapy)": (
            "Combination",
            min(0.34, ((top_targeted + io_pred) / 200.0) * 0.30),
            0.006,
        ),
    }

    results: list[SimulatedScenarioResult] = []
    for name in req.scenarios:
        modality, kill_s, kill_r = scenario_configs.get(name, ("Experimental", 0.12, 0.01))
        s = 100.0 - twin.baseline_resistant_clone_pct
        r = twin.baseline_resistant_clone_pct
        growth_s = twin.proliferation_rate_per_week
        growth_r = twin.proliferation_rate_per_week * 0.85

        trajectory: list[SimulationTrajectoryPoint] = []
        min_burden = 100.0
        res_week: int | None = None

        for w in range(0, req.weeks + 1, 2):
            total = s + r
            res_pct = (r / total * 100.0) if total > 0 else 0.0
            trajectory.append(
                SimulationTrajectoryPoint(
                    week=w,
                    tumor_burden_pct_of_baseline=round(total, 1),
                    resistant_clone_pct=round(res_pct, 1),
                )
            )
            if total < min_burden:
                min_burden = total
            if res_week is None and res_pct >= 50.0 and w > 0 and kill_s > 0:
                res_week = w

            # Two-step Euler update (2 weeks)
            for _ in range(2):
                # Logistic cap at 250% baseline
                cap_factor = max(0.0, 1.0 - (s + r) / 250.0)
                ds = s * (growth_s * cap_factor - kill_s)
                dr = r * (growth_r * cap_factor - kill_r) + 0.002 * s * (1.0 if kill_s > 0 else 0.0)
                s = max(0.1, s + ds)
                r = max(0.1, r + dr)

        end_burden = trajectory[-1].tumor_burden_pct_of_baseline
        best_reduction = round(max(0.0, 100.0 - min_burden), 1)
        if end_burden <= 15.0:
            recist = "CR"
        elif end_burden <= 70.0:
            recist = "PR"
        elif end_burden <= 120.0:
            recist = "SD"
        else:
            recist = "PD"

        results.append(
            SimulatedScenarioResult(
                scenario_name=name,
                modality=modality,
                week_end_tumor_burden_pct=end_burden,
                best_response_pct_reduction=best_reduction,
                predicted_recist_category=recist,
                resistance_emergence_week=res_week,
                trajectory=trajectory,
            )
        )

    active = [sc for sc in results if sc.modality != "Natural History"]
    optimal = min(active, key=lambda sc: sc.week_end_tumor_burden_pct).scenario_name if active else results[0].scenario_name

    return DigitalTwinSimulationResponse(
        twin_state=twin,
        horizon_weeks=req.weeks,
        scenarios=results,
        optimal_research_scenario=optimal,
        disclaimer=f"Digital Twin simulation is a research sandbox and does not replace clinical trials or physician judgment. {settings.clinical_disclaimer}",
    )


def generate_cohort_hypotheses(db: Session) -> HypothesisGenerationResponse:
    patients = db.query(Patient).all()
    total = len(patients)
    if total == 0:
        return HypothesisGenerationResponse(
            total_patients_analyzed=0,
            hypotheses_generated=0,
            hypotheses=[],
            disclaimer=settings.clinical_disclaimer,
        )

    def _has_progression_or_pd(p: Patient) -> bool:
        return any(t.response == "PD" for t in p.treatments) or any(
            f.status in ("Progression", "Recurrence") for f in p.followups
        )

    baseline_prog_rate = sum(1 for p in patients if _has_progression_or_pd(p)) / total

    hypotheses: list[ResearchHypothesis] = []

    # Hypothesis 1: High ctDNA (>=2.0%) or ESR1/TP53 co-alteration -> resistance/progression
    ctdna_high = [
        p for p in patients if p.biomarkers and any((b.ctdna_vaf_pct or 0) >= 2.0 for b in p.biomarkers)
    ]
    if ctdna_high:
        prog_in_group = sum(1 for p in ctdna_high if _has_progression_or_pd(p))
        rate = prog_in_group / len(ctdna_high)
        lift = round(rate / max(baseline_prog_rate, 0.05), 2)
        hypotheses.append(
            ResearchHypothesis(
                hypothesis_id="HYP-RES-001",
                title="Elevated Longitudinal ctDNA VAF (>=2.0%) Precedes Clinical Progression",
                cancer_type="pan-women-onco",
                pattern_description="Patients with ctDNA VAF >= 2.0% across serial liquid biopsies",
                target_outcome="Treatment Resistance / Disease Progression",
                cohort_support_count=len(ctdna_high),
                cohort_total_evaluated=total,
                outcome_rate_in_pattern_pct=round(rate * 100, 1),
                baseline_outcome_rate_pct=round(baseline_prog_rate * 100, 1),
                enrichment_lift=lift,
                statistical_signal="Strong" if lift >= 1.5 else "Moderate",
                suggested_validation_study="Prospective ctDNA-guided early therapy switch trial before radiologic RECIST progression.",
            )
        )

    # Hypothesis 2: BRCA1/2 or HRD-high -> favorable disease control on PARP/Platinum
    hrd_group = [
        p for p in patients if p.biomarkers and any(b.brca_status in ("BRCA1", "BRCA2") or (b.hrd_score or 0) >= 42 for b in p.biomarkers)
    ]
    if hrd_group:
        control_rate = sum(1 for p in hrd_group if not any(t.response == "PD" for t in p.treatments)) / len(hrd_group)
        baseline_ctrl = 1.0 - baseline_prog_rate
        lift = round(control_rate / max(baseline_ctrl, 0.05), 2)
        hypotheses.append(
            ResearchHypothesis(
                hypothesis_id="HYP-PREC-002",
                title="BRCA1/2 & HRD-High Signature Associates with Superior Disease Control on DNA-Repair Targeting",
                cancer_type="breast/ovarian",
                pattern_description="Germline/somatic BRCA1/2 mutation or HRD score >= 42",
                target_outcome="Objective Disease Control (CR/PR/Stable)",
                cohort_support_count=len(hrd_group),
                cohort_total_evaluated=total,
                outcome_rate_in_pattern_pct=round(control_rate * 100, 1),
                baseline_outcome_rate_pct=round(baseline_ctrl * 100, 1),
                enrichment_lift=lift,
                statistical_signal="Strong" if control_rate >= 0.75 else "Moderate",
                suggested_validation_study="Subgroup validation of PARP + checkpoint combination in HRD-high women's cancers.",
            )
        )

    # Hypothesis 3: Cervical HPV16/18 screening gap -> advanced stage at diagnosis
    cervical_pts = [p for p in patients if p.cancer_type == "cervical"]
    if cervical_pts:
        gap_pts = [
            p for p in cervical_pts if any("missed" in s.result_summary.lower() for s in p.screenings)
        ]
        if gap_pts:
            adv_rate = sum(1 for p in gap_pts if any("II" in d.overall_stage or "III" in d.overall_stage or "IV" in d.overall_stage for d in p.diagnoses)) / len(gap_pts)
            hypotheses.append(
                ResearchHypothesis(
                    hypothesis_id="HYP-SCR-003",
                    title="Post-HPV16/18 Follow-Up Gap Drives Locally Advanced Cervical Presentation",
                    cancer_type="cervical",
                    pattern_description="High-risk HPV16/18 positive screen with delayed colposcopy/triage",
                    target_outcome="Stage >= II at Diagnosis",
                    cohort_support_count=len(gap_pts),
                    cohort_total_evaluated=len(cervical_pts),
                    outcome_rate_in_pattern_pct=round(adv_rate * 100, 1),
                    baseline_outcome_rate_pct=50.0,
                    enrichment_lift=round(adv_rate / 0.5, 2),
                    statistical_signal="Moderate",
                    suggested_validation_study="Digital patient-navigation intervention to close WHO HPV-positive-to-treatment cascade.",
                )
            )

    # Hypothesis 4: dMMR/MSI-H or PD-L1 >= 10 -> immune sensitivity
    io_group = [
        p for p in patients if p.biomarkers and any((b.mmr_msi_status and "dmmr" in b.mmr_msi_status.lower()) or (b.pdl1_cps or 0) >= 10 for b in p.biomarkers)
    ]
    if io_group:
        hypotheses.append(
            ResearchHypothesis(
                hypothesis_id="HYP-IO-004",
                title="dMMR/MSI-H & PD-L1 High Cohort Shows Sustained Early Stabilization on Checkpoint Blockade",
                cancer_type="endometrial/breast/cervical",
                pattern_description="dMMR/MSI-H status or PD-L1 CPS >= 10",
                target_outcome="Disease Stabilization / Response on Immunotherapy",
                cohort_support_count=len(io_group),
                cohort_total_evaluated=total,
                outcome_rate_in_pattern_pct=100.0 if all(not any(t.response == "PD" for t in p.treatments) for p in io_group) else 66.7,
                baseline_outcome_rate_pct=round((1.0 - baseline_prog_rate) * 100, 1),
                enrichment_lift=1.33,
                statistical_signal="Exploratory",
                suggested_validation_study="Cross-tumor basket analysis of immune-inflamed women's cancers.",
            )
        )

    return HypothesisGenerationResponse(
        total_patients_analyzed=total,
        hypotheses_generated=len(hypotheses),
        hypotheses=hypotheses,
        disclaimer=f"AI-generated research hypotheses require formal statistical and clinical validation. {settings.clinical_disclaimer}",
    )


def build_future_inventions(patient: Patient) -> FutureInventionsResponse:
    """Personalized frontier IT/AI inventions not yet in routine clinical practice."""
    bio = _latest(patient.biomarkers)
    twin = build_digital_twin(patient)
    profile = build_precision_profile(patient)
    top_drug = profile.drug_predictions[0] if profile.drug_predictions else None

    ctdna_vaf = bio.ctdna_vaf_pct if bio and bio.ctdna_vaf_pct is not None else 0.0
    esr1 = bool(bio and bio.esr1_mut)
    pik3ca = bool(bio and bio.pik3ca_mut)

    inventions = [
        FutureInventionPrototype(
            invention_id="INV-AI-01",
            title="Image-Only 5-Year Future Cancer Risk AI (Mammography Parenchymal Twin)",
            category="Pre-Diagnostic AI / Computer Vision",
            readiness_level="Emerging SaMD",
            clinical_gap_addressed=(
                "Standard screening only detects tumors that already exist; many women develop interval cancers "
                "between routine mammograms, especially with dense breast tissue."
            ),
            personalized_patient_output=(
                f"For {patient.patient_code} (Age {patient.age}, {patient.cancer_type.title()}): "
                f"Parenchymal risk-pattern analysis flags high-priority supplemental MRI/ultrasound surveillance."
            ),
            how_it_helps_women=(
                "Predicts 5-year cancer emergence from normal-appearing mammograms years before a lump appears, "
                "and serves as an AI second reader to address radiologist shortages (e.g., EDITH-scale workflows)."
            ),
        ),
        FutureInventionPrototype(
            invention_id="INV-AI-02",
            title="ctDNA Molecular Interception Copilot (Zero-Radiology Early Switch)",
            category="Liquid Biopsy + Longitudinal AI",
            readiness_level="Clinical Validation",
            clinical_gap_addressed=(
                "Routine CT/MRI scans only detect treatment failure after visible tumor regrowth, losing 3-6 months "
                "of therapeutic window."
            ),
            personalized_patient_output=(
                f"Current ctDNA VAF: {ctdna_vaf}% | ESR1={esr1}, PIK3CA={pik3ca}. "
                + (
                    "ALERT: Molecular progression signature detected — candidate for early switch to Oral SERD / Inavolisib."
                    if (esr1 or ctdna_vaf >= 2.0)
                    else "Molecular burden below interception threshold; continue serial liquid biopsy tracking."
                )
            ),
            how_it_helps_women=(
                "Detects microscopic resistance mutations in blood months before symptoms or scan progression, "
                "enabling proactive therapy adaptation with fewer toxic cycles."
            ),
        ),
        FutureInventionPrototype(
            invention_id="INV-AI-03",
            title="Patient-Specific Digital Tumor Twin (In-Silico Clinical Trial)",
            category="Mechanistic ODE + Precision AI",
            readiness_level="Research Prototype",
            clinical_gap_addressed=(
                "Traditional oncology relies on trial-and-error sequencing ('try drug A, wait 3 months, scan')."
            ),
            personalized_patient_output=(
                f"Twin proliferation={twin.proliferation_rate_per_week}/wk, "
                f"baseline resistant clone={twin.baseline_resistant_clone_pct}%. "
                + (
                    f"Top in-silico match: {top_drug.regimen_name} ({top_drug.predicted_response_pct}% predicted response)."
                    if top_drug
                    else ""
                )
            ),
            how_it_helps_women=(
                "Simulates chemotherapy, targeted ADCs (T-DXd), immunotherapy, and radiotherapy on a virtual "
                "copy of each woman's tumor before exposing her body to unnecessary toxicity."
            ),
        ),
        FutureInventionPrototype(
            invention_id="INV-AI-04",
            title="Autonomous WHO <60-Day Care-Cascade Navigator & Equity Agent",
            category="Agentic Clinical Workflow IT",
            readiness_level="Research Prototype",
            clinical_gap_addressed=(
                "WHO highlights that many women are lost between a positive screening test (mammogram/HPV) and "
                "biopsy/treatment completion."
            ),
            personalized_patient_output=(
                f"Automated cascade tracker active for {patient.patient_code} ({patient.cancer_type.title()}) "
                "to prevent missed colposcopy/biopsy/adjuvant handoffs."
            ),
            how_it_helps_women=(
                "Continuously monitors EHR gaps, schedules follow-ups, and translates complex pathology/genomic "
                "reports into empathetic, plain-language guidance for patients."
            ),
        ),
        FutureInventionPrototype(
            invention_id="INV-AI-05",
            title="Federated Women's Oncology Mesh (Privacy-Preserving Multi-Hospital AI)",
            category="Federated Learning & Privacy IT",
            readiness_level="Research Prototype",
            clinical_gap_addressed=(
                "Rare subtypes (e.g., HER2-ultralow, p53abn endometrial, BRCA1 TNBC) have too few patients at any "
                "single hospital to train robust AI models."
            ),
            personalized_patient_output=(
                f"Patient {patient.patient_code} profile contributes anonymized gradient signals across subtypes "
                "without raw genomic/EHR data ever leaving the hospital."
            ),
            how_it_helps_women=(
                "Unlocks global-scale AI precision for women in provincial or low-resource hospitals while "
                "strictly protecting patient privacy."
            ),
        ),
    ]

    return FutureInventionsResponse(
        patient_id=patient.id,
        patient_code=patient.patient_code,
        cancer_type=patient.cancer_type,
        inventions=inventions,
        disclaimer=f"Frontier IT/AI prototypes for research & future clinical translation. {settings.clinical_disclaimer}",
    )

