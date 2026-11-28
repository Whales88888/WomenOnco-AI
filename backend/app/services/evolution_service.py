from app.core.config import settings
from app.models.patient import Patient
from app.schemas.evolution import (
    EvolutionStageNode,
    MetastasisPredictionResponse,
    OrganMetastasisRisk,
    RecurrenceHorizon,
    RecurrencePredictionResponse,
    ResistancePredictionResponse,
    TumorEvolutionResponse,
)
from app.services.clinical_ai_service import _infer_subtype, run_staging_support


def _latest(items):
    return items[-1] if items else None


def predict_treatment_resistance(patient: Patient) -> ResistancePredictionResponse:
    bio_list = patient.biomarkers
    bio = _latest(bio_list)
    last_tx = _latest(patient.treatments)
    last_fu = _latest(patient.followups)

    prob = 0.18
    mechanisms: list[str] = []
    signals: list[str] = []

    # Longitudinal ctDNA trend
    if len(bio_list) >= 2:
        first_ct = bio_list[0].ctdna_vaf_pct
        last_ct = bio_list[-1].ctdna_vaf_pct
        if first_ct is not None and last_ct is not None and last_ct > first_ct * 1.4:
            prob += 0.28
            signals.append(f"ctDNA VAF rising longitudinally ({first_ct}% -> {last_ct}%): molecular progression.")
        elif first_ct is not None and last_ct is not None and last_ct < first_ct * 0.5:
            prob -= 0.08
            signals.append(f"ctDNA VAF cleared/declined ({first_ct}% -> {last_ct}%): favorable molecular response.")

        first_ca = bio_list[0].ca125_u_ml
        last_ca = bio_list[-1].ca125_u_ml
        if first_ca and last_ca and last_ca > first_ca * 1.3:
            prob += 0.22
            signals.append(f"CA-125 rebounding ({first_ca} -> {last_ca} U/mL).")

    if bio:
        if bio.esr1_mut:
            prob += 0.28
            mechanisms.append("Acquired ESR1 ligand-binding mutation driving ligand-independent ER signaling.")
        if bio.pik3ca_mut:
            prob += 0.14
            mechanisms.append("PI3K/AKT/mTOR pathway bypass activation (PIK3CA).")
        if bio.tp53_mut:
            prob += 0.12
            mechanisms.append("TP53 loss-of-function impairing apoptosis & DNA damage checkpoint.")
        if bio.brca_status == "WT" and patient.cancer_type == "ovarian" and (bio.hrd_score or 0) < 42:
            prob += 0.15
            mechanisms.append("HR-proficient phenotype reduces platinum/PARP synthetic lethality.")

    if last_tx and last_tx.response == "PD":
        prob += 0.25
        signals.append(f"Recent progressive disease (PD) documented on {last_tx.regimen_name}.")
    if last_fu and last_fu.status in ("Progression", "Recurrence"):
        prob += 0.15
        signals.append(f"Follow-up status indicates {last_fu.status}.")

    prob = round(max(0.05, min(0.96, prob)), 2)
    if prob >= 0.75:
        tier = "Imminent"
    elif prob >= 0.5:
        tier = "High"
    elif prob >= 0.3:
        tier = "Moderate"
    else:
        tier = "Low"

    if not mechanisms:
        mechanisms.append("No dominant genomic resistance driver detected in current panel.")
    if not signals:
        signals.append("Longitudinal biomarkers currently stable.")

    next_research = [
        "Repeat liquid biopsy (ctDNA NGS) to track emerging resistant subclones.",
        "Evaluate biomarker-matched next-line switch (see Tier 3 Precision Profile).",
    ]

    return ResistancePredictionResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        current_or_last_regimen=last_tx.regimen_name if last_tx else "Treatment-naive",
        resistance_probability=prob,
        resistance_risk_tier=tier,
        suspected_mechanisms=mechanisms,
        longitudinal_signals=signals,
        suggested_monitoring_or_research_next=next_research,
        disclaimer=settings.clinical_disclaimer,
    )


def predict_metastasis_risk(patient: Patient) -> MetastasisPredictionResponse:
    img = _latest(patient.imaging_records)
    pat = _latest(patient.pathology_records)
    bio = _latest(patient.biomarkers)
    subtype = _infer_subtype(patient)
    stage = run_staging_support(patient).overall_stage

    base_mod = 0.0
    if "IV" in stage:
        base_mod += 28.0
    elif "III" in stage:
        base_mod += 16.0
    elif "II" in stage:
        base_mod += 8.0
    if pat and pat.lymphovascular_invasion:
        base_mod += 9.0
    if img and img.lymph_nodes_involved > 0:
        base_mod += min(15.0, img.lymph_nodes_involved * 4.5)

    existing_mets = set(m.lower() for m in (img.metastasis_sites if img else []))

    def _organ_risk(organ: str, base_pct: float, factors: list[str]) -> OrganMetastasisRisk:
        pct = base_pct + base_mod
        if organ.lower() in existing_mets:
            pct = max(pct, 88.0)
            factors = [f"Existing radiologic involvement in {organ}"] + factors
        pct = round(max(4.0, min(95.0, pct)), 1)
        lvl = "High" if pct >= 50 else ("Moderate" if pct >= 25 else "Low")
        return OrganMetastasisRisk(organ=organ, estimated_risk_pct=pct, risk_level=lvl, contributing_factors=factors)

    organ_risks: list[OrganMetastasisRisk] = []
    if patient.cancer_type == "breast":
        bone_base = 24.0 if "Luminal" in subtype else 14.0
        lung_base = 22.0 if "TNBC" in subtype else 13.0
        liver_base = 20.0 if ("HER2" in subtype or (bio and bio.esr1_mut)) else 12.0
        brain_base = 18.0 if ("HER2" in subtype or "TNBC" in subtype) else 6.0
        organ_risks = [
            _organ_risk("Bone", bone_base, ["ER+ luminal osteotropism" if "Luminal" in subtype else "Systemic dissemination"]),
            _organ_risk("Lung", lung_base, ["Basal/TNBC pulmonary tropism" if "TNBC" in subtype else "Hematogenous spread"]),
            _organ_risk("Liver", liver_base, ["ESR1/HER2 hepatic tropism" if liver_base > 15 else "Visceral risk"]),
            _organ_risk("Brain", brain_base, ["HER2+/TNBC CNS tropism" if brain_base > 10 else "Low baseline CNS tropism"]),
        ]
    elif patient.cancer_type == "ovarian":
        organ_risks = [
            _organ_risk("Peritoneum", 48.0, ["Transcoelomic peritoneal seeding"]),
            _organ_risk("Liver", 22.0, ["Capsular / parenchymal extension"]),
            _organ_risk("Pleura", 18.0, ["Diaphragmatic lymphatic spread"]),
        ]
    elif patient.cancer_type == "cervical":
        organ_risks = [
            _organ_risk("Pelvic/Para-aortic Lymph Nodes", 32.0, ["Lymphatic drainage pathway"]),
            _organ_risk("Lung", 16.0, ["Hematogenous spread in locally advanced disease"]),
            _organ_risk("Bone", 10.0, ["Vertebral/pelvic osseous risk"]),
        ]
    else:  # endometrial
        organ_risks = [
            _organ_risk("Pelvic/Para-aortic Lymph Nodes", 26.0, ["Myometrial invasion & LVI"]),
            _organ_risk("Lung", 15.0, ["Most common distant visceral site"]),
            _organ_risk("Peritoneum", 24.0 if "p53abn" in subtype else 10.0, ["Serous/p53abn transperitoneal spread"]),
        ]

    organ_risks.sort(key=lambda o: o.estimated_risk_pct, reverse=True)
    overall = round(min(96.0, max(o.estimated_risk_pct for o in organ_risks)), 1)

    return MetastasisPredictionResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        overall_metastatic_risk_pct=overall,
        organ_risks=organ_risks,
        disclaimer=f"Estimated metastatic risk based on clinical-genomic patterns, not a deterministic diagnosis. {settings.clinical_disclaimer}",
    )


def predict_recurrence_risk(patient: Patient) -> RecurrencePredictionResponse:
    pat = _latest(patient.pathology_records)
    bio = _latest(patient.biomarkers)
    img = _latest(patient.imaging_records)
    stage = run_staging_support(patient).overall_stage

    score = 0.14
    drivers: list[str] = []

    if "IV" in stage:
        score += 0.45
        drivers.append(f"Advanced stage ({stage})")
    elif "III" in stage:
        score += 0.30
        drivers.append(f"Locally advanced / nodal stage ({stage})")
    elif "II" in stage:
        score += 0.16
        drivers.append(f"Intermediate stage ({stage})")

    if pat and pat.lymphovascular_invasion:
        score += 0.10
        drivers.append("Lymphovascular invasion (LVI) present")
    if pat and pat.grade == "G3":
        score += 0.08
        drivers.append("High histologic grade (G3)")
    if bio and (bio.ctdna_vaf_pct or 0) >= 1.5:
        score += 0.14
        drivers.append(f"Elevated ctDNA burden ({bio.ctdna_vaf_pct}%)")
    if bio and bio.pole_mut:
        score -= 0.12
        drivers.append("POLEmut ultramutated protective signature")
    if img and img.metastasis_sites:
        score += 0.12
        drivers.append("History of distant/peritoneal involvement")

    score = round(max(0.05, min(0.95, score)), 2)
    category = "High" if score >= 0.55 else ("Intermediate" if score >= 0.30 else "Low")

    horizons = []
    for yr, factor in [(1, 0.45), (3, 0.80), (5, 1.0)]:
        rec_pct = round(min(95.0, score * 100.0 * factor), 1)
        horizons.append(
            RecurrenceHorizon(
                horizon_years=yr,
                estimated_recurrence_risk_pct=rec_pct,
                recurrence_free_survival_pct=round(100.0 - rec_pct, 1),
            )
        )

    return RecurrencePredictionResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        longitudinal_risk_score=score,
        risk_category=category,
        horizons=horizons,
        historical_drivers=drivers or ["Early-stage low-risk longitudinal profile"],
        disclaimer=settings.clinical_disclaimer,
    )


def model_tumor_evolution(patient: Patient) -> TumorEvolutionResponse:
    bio = _latest(patient.biomarkers)
    subtype = _infer_subtype(patient)
    last_tx = _latest(patient.treatments)
    tx_name = last_tx.regimen_name if last_tx else "Systemic Therapy"

    if patient.cancer_type == "breast" and (bio and bio.esr1_mut):
        escape = "ESR1 ligand-independent reactivation + PI3K bypass"
        clone_c = "ESR1-D538G / PIK3CA Resistant Clone"
        muts_2 = ["PIK3CA H1047R expansion"]
        muts_3 = ["ESR1 D538G clonal sweep"]
    elif patient.cancer_type == "ovarian":
        escape = "Homologous recombination restoration / efflux upregulation"
        clone_c = "Platinum/PARP-Resistant Subclone"
        muts_2 = ["TP53 clonal stabilization", "CCNE1 amplification"]
        muts_3 = ["BRCA reversion / MDR1 upregulation"]
    elif patient.cancer_type == "endometrial" and bio and bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
        escape = "Beta-2-microglobulin (B2M) / JAK1 antigen-presentation escape"
        clone_c = "Immune-Evasive Subclone"
        muts_2 = ["Neoantigen hypermutation"]
        muts_3 = ["B2M / JAK1 loss under checkpoint pressure"]
    else:
        escape = "TP53-driven genomic instability & pathway bypass"
        clone_c = "Therapy-Tolerant Persister Clone"
        muts_2 = ["Subclonal driver diversification"]
        muts_3 = ["Resistant clone selection"]

    trajectory = [
        EvolutionStageNode(
            step=1,
            label="Tumor A (Baseline)",
            dominant_clone=f"Founder {subtype} Clone",
            clonal_fractions={"Founder Sensitive": 0.88, "Pre-existing Minor Subclone": 0.12},
            mutation_events=["Initiating driver alterations"],
            selective_pressure="Host immune surveillance",
            estimated_resistance_fraction=0.12,
        ),
        EvolutionStageNode(
            step=2,
            label="Tumor B (Mutation & Diversification)",
            dominant_clone="Diversified Intermediate Clone",
            clonal_fractions={"Founder Sensitive": 0.58, "Intermediate Mutant": 0.30, clone_c: 0.12},
            mutation_events=muts_2,
            selective_pressure="Microenvironmental hypoxia & proliferation",
            estimated_resistance_fraction=0.28,
        ),
        EvolutionStageNode(
            step=3,
            label="Tumor C (Under Treatment Pressure)",
            dominant_clone=clone_c if (bio and (bio.esr1_mut or (bio.ctdna_vaf_pct or 0) > 2.5)) else "Drug-Tolerant Persister",
            clonal_fractions={"Founder Sensitive": 0.15, "Intermediate Mutant": 0.25, clone_c: 0.60},
            mutation_events=muts_3,
            selective_pressure=f"Therapeutic selection ({tx_name})",
            estimated_resistance_fraction=0.60,
        ),
    ]

    return TumorEvolutionResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        baseline_subtype=subtype,
        evolution_trajectory=trajectory,
        dominant_escape_pathway=escape,
        disclaimer=f"Research clonal evolution model; requires longitudinal sequencing to confirm. {settings.clinical_disclaimer}",
    )
