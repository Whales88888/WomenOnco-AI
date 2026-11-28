from app.core.config import settings
from app.models.patient import Patient
from app.schemas.precision import DrugResponsePrediction, PersonalizedProfileResponse
from app.services.clinical_ai_service import _infer_subtype, run_staging_support


def _latest(items):
    return items[-1] if items else None


def build_precision_profile(patient: Patient) -> PersonalizedProfileResponse:
    bio = _latest(patient.biomarkers)
    img = _latest(patient.imaging_records)
    diag = _latest(patient.diagnoses)
    stage = diag.overall_stage if diag else run_staging_support(patient).overall_stage
    subtype = _infer_subtype(patient)

    genomic_drivers: list[str] = []
    actionable: list[str] = []

    if bio:
        if bio.brca_status and bio.brca_status != "WT":
            genomic_drivers.append(f"{bio.brca_status} pathogenic variant")
            actionable.append(f"{bio.brca_status}+ -> PARP inhibitor sensitivity")
        if bio.pik3ca_mut:
            genomic_drivers.append("PIK3CA activating mutation")
            actionable.append("PIK3CA+ -> PI3K/AKT pathway targetable")
        if bio.esr1_mut:
            genomic_drivers.append("ESR1 ligand-binding domain mutation (acquired)")
            actionable.append("ESR1+ -> Aromatase inhibitor resistance; oral SERD/Fulvestrant preferred")
        if bio.tp53_mut:
            genomic_drivers.append("TP53 loss-of-function")
        if bio.pole_mut:
            genomic_drivers.append("POLE exonuclease domain mutation")
            actionable.append("POLEmut -> Ultramutated, favorable prognosis")
        if bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
            genomic_drivers.append("dMMR / MSI-H")
            actionable.append("dMMR/MSI-H -> High checkpoint inhibitor response")
        if bio.er_status == "Positive":
            actionable.append("ER+ -> Endocrine / CDK4/6 pathway")
        if bio.her2_status in ("3+/Positive", "Positive"):
            actionable.append("HER2+ -> Anti-HER2 ADC / mAb")
        if (bio.pdl1_cps or 0) >= 10:
            actionable.append(f"PD-L1 CPS {bio.pdl1_cps} -> Immunotherapy eligible")

    prior_tx = [f"{t.regimen_name} ({t.response})" for t in patient.treatments]

    # Compute normalized indices
    size_mm = img.tumor_size_mm if img and img.tumor_size_mm is not None else 20.0
    ctdna = bio.ctdna_vaf_pct if bio and bio.ctdna_vaf_pct is not None else 0.5
    mets_penalty = 2.0 * len(img.metastasis_sites) if img else 0.0
    tumor_burden_index = round(min(10.0, (size_mm / 15.0) + (ctdna * 0.7) + mets_penalty), 2)

    immune_score = 0.2
    if bio:
        if bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
            immune_score += 0.55
        if bio.pole_mut:
            immune_score += 0.45
        if (bio.pdl1_cps or 0) >= 10:
            immune_score += 0.35
        elif (bio.pdl1_cps or 0) >= 1:
            immune_score += 0.15
    immune_score = round(min(0.98, immune_score), 2)

    hrd_vuln = 0.15
    if bio:
        if bio.brca_status in ("BRCA1", "BRCA2"):
            hrd_vuln = 0.88
        elif (bio.hrd_score or 0) >= 42:
            hrd_vuln = 0.76
    hrd_vuln = round(hrd_vuln, 2)

    predictions = _predict_regimen_responses(patient, bio, immune_score, hrd_vuln)

    return PersonalizedProfileResponse(
        patient_id=patient.id,
        patient_code=patient.patient_code,
        cancer_type=patient.cancer_type,
        age=patient.age,
        stage=stage,
        molecular_subtype=subtype,
        genomic_drivers=genomic_drivers or ["No high-penetrance driver mutation recorded"],
        actionable_biomarkers=actionable or ["Standard clinical-pathologic profile"],
        prior_treatment_summary=prior_tx or ["Treatment-naive"],
        tumor_burden_index=tumor_burden_index,
        immune_sensitivity_score=immune_score,
        hrd_vulnerability_score=hrd_vuln,
        drug_predictions=predictions,
        disclaimer=f"Decision-support / research prediction only; not an automated treatment order. {settings.clinical_disclaimer}",
    )


def _predict_regimen_responses(patient: Patient, bio, immune_score: float, hrd_vuln: float) -> list[DrugResponsePrediction]:
    preds: list[DrugResponsePrediction] = []
    prior_pd = [t.regimen_name.lower() for t in patient.treatments if t.response == "PD"]

    def _clamp(val: float) -> float:
        return round(max(5.0, min(95.0, val)), 1)

    if patient.cancer_type == "breast":
        # Endocrine + CDK4/6i
        ai_score = 72.0 if (bio and bio.er_status == "Positive") else 14.0
        pos, neg = [], []
        if bio and bio.er_status == "Positive":
            pos.append("ER-positive luminal signaling")
        else:
            neg.append("ER-negative tumor")
        if bio and bio.esr1_mut:
            ai_score -= 34.0
            neg.append("Acquired ESR1 mutation confers aromatase inhibitor resistance")
        ai_score = _clamp(ai_score)
        preds.append(
            DrugResponsePrediction(
                regimen_name="Aromatase Inhibitor + CDK4/6 Inhibitor",
                drug_class="Endocrine + Targeted",
                predicted_response_pct=ai_score,
                confidence_interval=(round(max(0, ai_score - 9), 1), round(min(100, ai_score + 9), 1)),
                match_tier="Biomarker-Matched" if ai_score >= 60 else "Low-Yield",
                positive_drivers=pos,
                negative_drivers=neg,
                safety_considerations=["Monitor ANC for neutropenia and QTc interval"],
            )
        )

        # Oral SERD (Elacestrant/Camizestrant) or Inavolisib + Palbociclib + Fulvestrant (INAVO120)
        serd_score = 81.0 if (bio and bio.er_status == "Positive" and (bio.esr1_mut or bio.pik3ca_mut)) else (62.0 if (bio and bio.er_status == "Positive") else 12.0)
        s_pos = []
        if bio and bio.esr1_mut:
            s_pos.append("ESR1 mutation retains sensitivity to Oral SERD (Elacestrant/Camizestrant)")
        if bio and bio.pik3ca_mut:
            s_pos.append("PIK3CA mutation targetable with Inavolisib + Palbociclib + Fulvestrant (INAVO120) or Capivasertib")
        serd_score = _clamp(serd_score)
        preds.append(
            DrugResponsePrediction(
                regimen_name="Oral SERD (Elacestrant/Camizestrant) or Inavolisib + Fulvestrant",
                drug_class="Targeted Endocrine Combination",
                predicted_response_pct=serd_score,
                confidence_interval=(round(max(0, serd_score - 8), 1), round(min(100, serd_score + 8), 1)),
                match_tier="Biomarker-Matched" if serd_score >= 65 else "Low-Yield",
                positive_drivers=s_pos or (["ER+ expression"] if (bio and bio.er_status == "Positive") else []),
                negative_drivers=[] if (bio and bio.er_status == "Positive") else ["ER-negative"],
                safety_considerations=["Monitor fasting glucose / stomatitis / hyperglycemia (Inavolisib/PI3Ki)"],
            )
        )

    # PARP Inhibitor (Breast gBRCA / Ovarian HRD+)
    parp_score = 84.0 if hrd_vuln >= 0.7 else 24.0
    preds.append(
        DrugResponsePrediction(
            regimen_name="Olaparib / Niraparib (PARP Inhibitor)",
            drug_class="DNA Damage Repair Targeted",
            predicted_response_pct=parp_score,
            confidence_interval=(round(max(0, parp_score - 7), 1), round(min(100, parp_score + 7), 1)),
            match_tier="Biomarker-Matched" if hrd_vuln >= 0.7 else "Low-Yield",
            positive_drivers=(["BRCA1/2 or HRD-high synthetic lethality"] if hrd_vuln >= 0.7 else []),
            negative_drivers=([] if hrd_vuln >= 0.7 else ["HR-proficient / BRCA wild-type"]),
            safety_considerations=["Monitor CBC for anemia/thrombocytopenia; rare MDS/AML risk"],
        )
    )

    # Immunotherapy (Pembrolizumab / Dostarlimab)
    io_score = _clamp(22.0 + immune_score * 68.0)
    io_pos = []
    if bio and bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
        io_pos.append("dMMR/MSI-H hypermutated neoantigen load")
    if bio and (bio.pdl1_cps or 0) >= 10:
        io_pos.append(f"High PD-L1 expression (CPS {bio.pdl1_cps})")
    preds.append(
        DrugResponsePrediction(
            regimen_name="Pembrolizumab / Dostarlimab (+/- Chemo)",
            drug_class="Immune Checkpoint Inhibitor",
            predicted_response_pct=io_score,
            confidence_interval=(round(max(0, io_score - 9), 1), round(min(100, io_score + 9), 1)),
            match_tier="Biomarker-Matched" if io_score >= 65 else ("Guideline-Standard" if io_score >= 45 else "Low-Yield"),
            positive_drivers=io_pos,
            negative_drivers=[] if io_pos else ["Immune-cold / pMMR / low PD-L1"],
            safety_considerations=["Monitor immune-related adverse events (thyroiditis, colitis, pneumonitis)"],
        )
    )

    # Anti-HER2 (if HER2+, HER2-low, or HER2-ultralow per DESTINY-Breast06)
    her2_val = bio.her2_status if bio else None
    if her2_val in ("3+/Positive", "Positive", "1+", "2+/ISH-", "Ultralow"):
        adc_score = 86.0 if her2_val in ("3+/Positive", "Positive") else (68.0 if her2_val in ("1+", "2+/ISH-") else 58.0)
        preds.append(
            DrugResponsePrediction(
                regimen_name="Trastuzumab Deruxtecan (T-DXd)",
                drug_class="Anti-HER2 Antibody-Drug Conjugate",
                predicted_response_pct=adc_score,
                confidence_interval=(round(adc_score - 8, 1), round(min(100, adc_score + 8), 1)),
                match_tier="Biomarker-Matched",
                positive_drivers=[f"HER2 expression ({her2_val}) enables ADC bystander effect (DESTINY-Breast06)"],
                negative_drivers=[],
                safety_considerations=["Proactive monitoring for interstitial lung disease (ILD)/pneumonitis"],
            )
        )

    # Platinum-Taxane Chemotherapy
    chemo_score = 62.0
    c_pos, c_neg = ["Broad cytotoxic activity across gynecologic/breast malignancies"], []
    if any("carboplatin" in r for r in prior_pd):
        chemo_score -= 36.0
        c_neg.append("Prior platinum progression indicates platinum resistance")
    chemo_score = _clamp(chemo_score)
    preds.append(
        DrugResponsePrediction(
            regimen_name="Platinum-Taxane Doublet (Carboplatin + Paclitaxel)",
            drug_class="Cytotoxic Chemotherapy",
            predicted_response_pct=chemo_score,
            confidence_interval=(round(max(0, chemo_score - 10), 1), round(min(100, chemo_score + 10), 1)),
            match_tier="Guideline-Standard" if chemo_score >= 50 else "Low-Yield",
            positive_drivers=c_pos,
            negative_drivers=c_neg,
            safety_considerations=["Neuropathy, myelosuppression, hypersensitivity prophylaxis"],
        )
    )

    preds.sort(key=lambda x: x.predicted_response_pct, reverse=True)
    return preds
