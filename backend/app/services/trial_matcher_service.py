from app.models.patient import Patient
from app.services.clinical_ai_service import run_staging_support


TRIAL_CATALOG = [
    {
        "trial_id": "NCT-2026-HER2-ADC",
        "title": "Next-Gen Anti-HER2 / TROP2 Bispecific ADC for HER2-Low & HER2-Ultralow Breast Cancer",
        "cancer_types": ["breast"],
        "required_biomarkers": ["HER2-low/ultralow"],
        "target_mechanism": "TROP2/HER2 Bispecific Antibody-Drug Conjugate",
        "phase": "Phase II/III (2026-2027)",
        "patient_benefit": "Extends potent ADC therapy to women previously classified as HER2-negative.",
    },
    {
        "trial_id": "NCT-2026-CTDNA-SERD",
        "title": "ctDNA-Guided Early Switch to Next-Gen Oral SERD + CDK4/6i Upon Emergent ESR1 Mutation",
        "cancer_types": ["breast"],
        "required_biomarkers": ["ER+", "ESR1_or_rising_ctDNA"],
        "target_mechanism": "Molecular Interception before Radiologic Progression",
        "phase": "Phase III (2026-2027)",
        "patient_benefit": "Intercepts endocrine resistance months before tumor regrowth on CT/MRI.",
    },
    {
        "trial_id": "NCT-2026-PI3K-INAVO",
        "title": "Inavolisib + Palbociclib + Fulvestrant for PIK3CA-Mutated HR+/HER2- Breast Cancer",
        "cancer_types": ["breast"],
        "required_biomarkers": ["ER+", "PIK3CA+"],
        "target_mechanism": "Mutant-Selective PI3Kalpha Degradation + CDK4/6 Blockade",
        "phase": "Phase III / Expanded Access",
        "patient_benefit": "Overcomes PI3K-driven resistance with improved tolerability.",
    },
    {
        "trial_id": "NCT-2026-PARP-IO",
        "title": "PARP Inhibitor + Anti-PD-1 + ATR Inhibitor for BRCA1/2 or HRD+ Breast/Ovarian Cancer",
        "cancer_types": ["breast", "ovarian"],
        "required_biomarkers": ["BRCA_or_HRD"],
        "target_mechanism": "Synthetic Lethality + STING Pathway Immune Activation",
        "phase": "Phase II (2026-2027)",
        "patient_benefit": "Delays or reverses platinum/PARP resistance in hereditary & HRD-high tumors.",
    },
    {
        "trial_id": "NCT-2026-DMMR-IO",
        "title": "Chemo-Free Immunotherapy + TIGIT/LAG3 Bispecific in dMMR/MSI-H Endometrial & Cervical Cancer",
        "cancer_types": ["endometrial", "cervical"],
        "required_biomarkers": ["dMMR_or_PDL1_high"],
        "target_mechanism": "Dual Immune Checkpoint Reactivation",
        "phase": "Phase II/III (2026-2027)",
        "patient_benefit": "Offers durable remission while sparing women from toxic platinum chemotherapy.",
    },
    {
        "trial_id": "NCT-2026-FR-ADC",
        "title": "Folate Receptor-Alpha / NaPi2b ADC for Platinum-Resistant Ovarian Cancer",
        "cancer_types": ["ovarian"],
        "required_biomarkers": ["platinum_resistant"],
        "target_mechanism": "Targeted Payload Delivery in Chemo-Resistant HGSOC",
        "phase": "Phase III (2026-2027)",
        "patient_benefit": "Provides an active targeted option when standard carboplatin stops working.",
    },
]


def match_clinical_trials(patient: Patient) -> dict:
    """Match a patient's longitudinal clinical-genomic profile to 2026-2027 precision trials."""
    bio = patient.biomarkers[-1] if patient.biomarkers else None
    stage = run_staging_support(patient).overall_stage
    has_pd_platinum = any("carboplatin" in t.regimen_name.lower() and t.response == "PD" for t in patient.treatments)

    matches = []
    for trial in TRIAL_CATALOG:
        if patient.cancer_type not in trial["cancer_types"]:
            continue

        reasons: list[str] = []
        gaps: list[str] = []
        score = 0.40

        for req in trial["required_biomarkers"]:
            if req == "HER2-low/ultralow":
                if bio and bio.her2_status in ("1+", "2+/ISH-", "Ultralow"):
                    score += 0.50
                    reasons.append(f"HER2 status ({bio.her2_status}) matches ADC inclusion")
                else:
                    gaps.append("Requires HER2-low/ultralow IHC")
            elif req == "ER+":
                if bio and bio.er_status == "Positive":
                    score += 0.25
                    reasons.append("ER-positive")
                else:
                    gaps.append("Requires ER+")
            elif req == "ESR1_or_rising_ctDNA":
                if bio and (bio.esr1_mut or (bio.ctdna_vaf_pct or 0) >= 2.0):
                    score += 0.30
                    reasons.append("ESR1 mutation / elevated ctDNA detected")
                else:
                    gaps.append("No ESR1/rising ctDNA signal yet")
            elif req == "PIK3CA+":
                if bio and bio.pik3ca_mut:
                    score += 0.30
                    reasons.append("PIK3CA mutation present")
                else:
                    gaps.append("Requires PIK3CA mutation")
            elif req == "BRCA_or_HRD":
                if bio and (bio.brca_status in ("BRCA1", "BRCA2") or (bio.hrd_score or 0) >= 42):
                    score += 0.50
                    reasons.append(f"BRCA={bio.brca_status}, HRD={bio.hrd_score}")
                else:
                    gaps.append("Requires BRCA1/2 or HRD >= 42")
            elif req == "dMMR_or_PDL1_high":
                if bio and ((bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower()) or (bio.pdl1_cps or 0) >= 10):
                    score += 0.50
                    reasons.append("dMMR/MSI-H or PD-L1 CPS >= 10")
                else:
                    gaps.append("Requires dMMR/MSI-H or PD-L1 CPS >= 10")
            elif req == "platinum_resistant":
                if has_pd_platinum or "IV" in stage:
                    score += 0.45
                    reasons.append("Platinum-resistant / advanced HGSOC profile")
                else:
                    gaps.append("For platinum-resistant progression")

        eligibility = "High Match" if not gaps and score >= 0.75 else ("Partial Match" if reasons else "Not Eligible")
        if eligibility != "Not Eligible":
            matches.append({
                "trial_id": trial["trial_id"],
                "title": trial["title"],
                "phase": trial["phase"],
                "target_mechanism": trial["target_mechanism"],
                "eligibility_status": eligibility,
                "match_score": round(min(0.98, score), 2),
                "matched_criteria": reasons,
                "missing_criteria": gaps,
                "patient_benefit": trial["patient_benefit"],
            })

    matches.sort(key=lambda m: m["match_score"], reverse=True)
    return {
        "patient_id": patient.id,
        "patient_code": patient.patient_code,
        "cancer_type": patient.cancer_type,
        "matched_trials_count": len(matches),
        "trials": matches,
    }
