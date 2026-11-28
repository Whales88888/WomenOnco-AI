from app.core.config import settings
from app.models.patient import Patient
from app.schemas.clinical_ai import (
    DiagnosisSupportResponse,
    EarlyDetectionResponse,
    StagingSupportResponse,
    TreatmentOption,
    TreatmentPlanResponse,
)


def _latest(items):
    return items[-1] if items else None


def _infer_subtype(patient: Patient) -> str:
    diag = _latest(patient.diagnoses)
    pat = _latest(patient.pathology_records)
    bio = _latest(patient.biomarkers)

    if pat and pat.molecular_subtype:
        return pat.molecular_subtype
    if diag and diag.molecular_subtype:
        return diag.molecular_subtype

    if patient.cancer_type == "breast" and bio:
        er = (bio.er_status or "").lower() == "positive"
        pr = (bio.pr_status or "").lower() == "positive"
        her2 = (bio.her2_status or "") in ("3+/Positive", "Positive", "3+")
        if her2:
            return "HER2-enriched" if not (er or pr) else "Luminal B (HER2+)"
        if er or pr:
            return "Luminal B" if (bio.ki67_pct or 0) >= 20 else "Luminal A"
        return "TNBC"

    if patient.cancer_type == "endometrial" and bio:
        if bio.pole_mut:
            return "POLEmut"
        if bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
            return "MMRd"
        if bio.tp53_mut:
            return "p53abn"
        return "NSMP"

    if patient.cancer_type == "ovarian" and bio:
        if bio.brca_status in ("BRCA1", "BRCA2") or (bio.hrd_score and bio.hrd_score >= 42):
            return f"{bio.brca_status or 'HRD'}-associated HGSOC"
        return "HRD-proficient HGSOC"

    return "Standard Clinical Subtype"


def run_early_detection(patient: Patient) -> EarlyDetectionResponse:
    scr = _latest(patient.screenings)
    bio = _latest(patient.biomarkers)
    img = _latest(patient.imaging_records)
    findings: list[str] = []
    next_steps: list[str] = []
    score = 0.15
    gap_detected = False

    if patient.cancer_type == "breast":
        if scr and scr.birads_score:
            findings.append(f"Mammography BI-RADS {scr.birads_score}: {scr.result_summary}")
            score += 0.14 * min(scr.birads_score, 5)
        if patient.family_history:
            findings.append("Positive family history of breast/ovarian cancer.")
            score += 0.12
        if bio and bio.brca_status in ("BRCA1", "BRCA2"):
            findings.append(f"High-penetrance germline predisposition: {bio.brca_status}+.")
            score += 0.15
        if patient.symptoms:
            findings.append(f"Clinical symptoms: {', '.join(patient.symptoms)}")
            score += 0.1
        next_steps.append("Perform/review core needle biopsy with ER/PR/HER2/Ki-67 IHC.")
        next_steps.append("Consider Breast MRI if dense tissue or BRCA1/2 carrier.")

    elif patient.cancer_type == "cervical":
        if scr and scr.hpv_genotype:
            findings.append(f"WHO HPV genotyping: {scr.hpv_genotype} detected.")
            if scr.hpv_genotype in ("HPV16", "HPV18"):
                score += 0.55
                next_steps.append("Immediate colposcopy + directed biopsy per WHO HPV16/18 triage guidance.")
            else:
                score += 0.35
                next_steps.append("Reflex cytology/VIA triage and 12-month follow-up.")
        if scr and scr.risk_flag == "high" and not patient.treatments:
            gap_detected = True
            findings.append("Screening-to-treatment cascade gap: high-risk HPV screen without recorded intervention.")
            score += 0.15
        if scr and "missed" in scr.result_summary.lower():
            gap_detected = True
            findings.append("Historical follow-up gap noted after positive HPV test.")
        if patient.symptoms:
            findings.append(f"Symptoms: {', '.join(patient.symptoms)}")
            score += 0.15

    elif patient.cancer_type == "ovarian":
        if bio and bio.ca125_u_ml is not None:
            findings.append(f"CA-125 = {bio.ca125_u_ml} U/mL" + (f", HE4 = {bio.he4_pmol_l} pmol/L" if bio.he4_pmol_l else ""))
            if bio.ca125_u_ml > 35:
                score += 0.35
            if bio.ca125_u_ml > 200:
                score += 0.2
        if img and img.birads_or_orads:
            findings.append(f"Pelvic imaging score: {img.birads_or_orads}")
            if "5" in img.birads_or_orads or "4" in img.birads_or_orads:
                score += 0.25
        if bio and bio.brca_status in ("BRCA1", "BRCA2"):
            findings.append(f"Hereditary risk: {bio.brca_status} mutation.")
            score += 0.1
        next_steps.append("Gynecologic oncology referral for surgical staging / tissue diagnosis.")

    elif patient.cancer_type == "endometrial":
        if any("bleeding" in s.lower() or "spotting" in s.lower() for s in patient.symptoms):
            findings.append("Postmenopausal bleeding/spotting reported (cardinal warning sign).")
            score += 0.35
        if img and img.endometrial_thickness_mm is not None:
            findings.append(f"Transvaginal US endometrial thickness: {img.endometrial_thickness_mm} mm.")
            if img.endometrial_thickness_mm > 4.0:
                score += 0.3
        if patient.bmi >= 28.0:
            findings.append(f"Elevated BMI ({patient.bmi}) increases unopposed estrogen risk.")
            score += 0.1
        if patient.family_history.get("lynch_suspected"):
            findings.append("Suspected Lynch syndrome family history.")
            score += 0.15
        next_steps.append("Endometrial biopsy (Pipelle or hysteroscopy D&C) + MMR/p53/POLE molecular profiling.")

    score = round(min(score, 0.99), 2)
    if score >= 0.75:
        tier = "Critical"
    elif score >= 0.5:
        tier = "High"
    elif score >= 0.3:
        tier = "Moderate"
    else:
        tier = "Low"

    if not findings:
        findings.append("Routine baseline screening profile; no acute high-risk markers recorded.")
    if not next_steps:
        next_steps.append("Continue age-appropriate guideline screening.")

    return EarlyDetectionResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        risk_score=score,
        risk_tier=tier,
        screening_gap_detected=gap_detected,
        key_findings=findings,
        recommended_next_steps=next_steps,
        disclaimer=settings.clinical_disclaimer,
    )


def run_diagnosis_support(patient: Patient) -> DiagnosisSupportResponse:
    img = _latest(patient.imaging_records)
    pat = _latest(patient.pathology_records)
    bio = _latest(patient.biomarkers)
    diag = _latest(patient.diagnoses)

    subtype = _infer_subtype(patient)
    biopsy_confirmed = bool(pat and pat.confirmed_by_biopsy)

    evidence: dict[str, list[str]] = {
        "imaging": [],
        "pathology": [],
        "biomarkers": [],
        "history": [],
    }

    if img:
        evidence["imaging"].append(
            f"{img.modality}: {img.findings or 'Lesion documented'} (Size: {img.tumor_size_mm or 'N/A'} mm, LN+: {img.lymph_nodes_involved})"
        )
    if pat:
        evidence["pathology"].append(
            f"{pat.histology}, Grade {pat.grade}, LVI: {'Present' if pat.lymphovascular_invasion else 'Absent'}"
        )
    if bio:
        b_items = []
        if bio.er_status:
            b_items.append(f"ER {bio.er_status}")
        if bio.pr_status:
            b_items.append(f"PR {bio.pr_status}")
        if bio.her2_status:
            b_items.append(f"HER2 {bio.her2_status}")
        if bio.brca_status and bio.brca_status != "WT":
            b_items.append(f"{bio.brca_status}+")
        if bio.mmr_msi_status:
            b_items.append(bio.mmr_msi_status)
        if bio.ca125_u_ml is not None:
            b_items.append(f"CA-125 {bio.ca125_u_ml} U/mL")
        if b_items:
            evidence["biomarkers"].extend(b_items)
    if patient.symptoms:
        evidence["history"].append(f"Symptoms: {', '.join(patient.symptoms)}")
    if patient.family_history:
        evidence["history"].append(f"Family history keys: {', '.join(patient.family_history.keys())}")

    confidence = 0.55
    if img:
        confidence += 0.12
    if bio:
        confidence += 0.12
    if biopsy_confirmed:
        confidence += 0.18
    confidence = round(min(confidence, 0.98), 2)

    suspected = (
        diag.primary_diagnosis
        if diag
        else (pat.histology if pat else f"Suspected {patient.cancer_type.title()} Malignancy")
    )

    workup = []
    if not biopsy_confirmed:
        workup.append("Obtain histopathologic biopsy confirmation before initiating definitive therapy.")
    if not bio:
        workup.append("Complete molecular & IHC biomarker panel.")
    if not img:
        workup.append("Complete staging cross-sectional imaging (CT/MRI/PET-CT).")
    if not workup:
        workup.append("Diagnostic workup complete; proceed to multidisciplinary tumor board review.")

    return DiagnosisSupportResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        suspected_diagnosis=suspected,
        molecular_subtype_impression=subtype,
        diagnostic_confidence=confidence,
        biopsy_confirmed=biopsy_confirmed,
        synthesized_evidence=evidence,
        recommended_workup=workup,
        disclaimer=f"Biopsy/pathology remains mandatory for diagnostic confirmation. {settings.clinical_disclaimer}",
    )


def run_staging_support(patient: Patient) -> StagingSupportResponse:
    img = _latest(patient.imaging_records)
    pat = _latest(patient.pathology_records)
    bio = _latest(patient.biomarkers)
    diag = _latest(patient.diagnoses)

    size_mm = img.tumor_size_mm if img and img.tumor_size_mm is not None else 20.0
    ln = img.lymph_nodes_involved if img else 0
    mets = img.metastasis_sites if img else []
    rationale: list[str] = []

    computed_tnm = None
    computed_figo = None

    if patient.cancer_type == "breast":
        t = "T1" if size_mm <= 20 else ("T2" if size_mm <= 50 else "T3")
        n = "N0" if ln == 0 else ("N1" if ln <= 3 else "N2")
        m = "M1" if mets else "M0"
        computed_tnm = f"{t} {n} {m}"
        rationale.append(f"Tumor size {size_mm} mm -> {t}; {ln} involved lymph node(s) -> {n}; Metastasis: {m}.")
        if m == "M1":
            overall = "Stage IV"
        elif n == "N2" or (t == "T3" and n != "N0"):
            overall = "Stage IIIA"
        elif (t == "T2" and n == "N1") or (t == "T3" and n == "N0"):
            overall = "Stage IIB"
        elif t == "T2" or n == "N1":
            overall = "Stage IIA"
        else:
            overall = "Stage IA"
        staging_system = "AJCC 8th Edition TNM"

    elif patient.cancer_type == "cervical":
        staging_system = "FIGO 2018 Cervical"
        if mets:
            computed_figo = "IVB"
        elif ln > 0 and size_mm > 40:
            computed_figo = "IIIC1 / IIB"
        elif size_mm > 40:
            computed_figo = "IB3"
        elif size_mm > 20:
            computed_figo = "IB2"
        elif size_mm <= 5:
            computed_figo = "IA1"
        else:
            computed_figo = "IB1"
        overall = f"Stage {computed_figo}"
        rationale.append(f"Cervical lesion {size_mm} mm, pelvic LN+={ln}, distant mets={len(mets)}.")

    elif patient.cancer_type == "ovarian":
        staging_system = "FIGO Ovarian"
        if any(site.lower() in ("liver", "lung", "pleura", "brain") for site in mets):
            computed_figo = "IVB"
        elif "Peritoneum" in mets or ln > 0:
            computed_figo = "IIIC"
        else:
            computed_figo = "IC"
        overall = f"Stage {computed_figo}"
        rationale.append(f"Ovarian/peritoneal spread: {mets or ['Confined']}; LN+={ln}.")

    else:  # endometrial
        staging_system = "FIGO 2023 Molecular-Integrated Endometrial"
        if mets:
            computed_figo = "IVB"
        elif ln > 0:
            computed_figo = "IIIC1"
        elif bio and bio.tp53_mut:
            computed_figo = "IC (p53abn)"
            rationale.append("TP53/p53abn molecular group upstages aggressive histology per FIGO 2023.")
        elif pat and pat.lymphovascular_invasion:
            computed_figo = "IIB"
        else:
            computed_figo = "IA"
        overall = f"Stage {computed_figo}"
        rationale.append(f"Endometrial tumor size {size_mm} mm, LN+={ln}, LVI={bool(pat and pat.lymphovascular_invasion)}.")

    recorded_match = None
    if diag:
        recorded_match = diag.overall_stage.lower() in overall.lower() or overall.lower() in diag.overall_stage.lower()

    return StagingSupportResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        staging_system=staging_system,
        computed_tnm=computed_tnm,
        computed_figo=computed_figo,
        overall_stage=diag.overall_stage if diag else overall,
        rationale=rationale,
        recorded_stage_match=recorded_match,
    )


def run_treatment_management(patient: Patient) -> TreatmentPlanResponse:
    diag = _latest(patient.diagnoses)
    bio = _latest(patient.biomarkers)
    stage = diag.overall_stage if diag else run_staging_support(patient).overall_stage
    subtype = _infer_subtype(patient)
    options: list[TreatmentOption] = []
    notes: list[str] = []

    if patient.cancer_type == "breast":
        options.append(
            TreatmentOption(
                modality="Surgery",
                regimen="Breast-conserving surgery + RT or Mastectomy + Sentinel LN Biopsy",
                intent="Curative",
                guideline_basis="WHO Breast Cancer / NCCN",
                priority="Primary",
            )
        )
        if "Luminal" in subtype or (bio and bio.er_status == "Positive"):
            options.append(
                TreatmentOption(
                    modality="Hormone + Targeted Therapy",
                    regimen="Aromatase Inhibitor / Fulvestrant + CDK4/6 inhibitor (Ribociclib/Abemaciclib)",
                    intent="Adjuvant",
                    guideline_basis="ER+ / HER2- Subtype Protocol",
                    priority="Primary",
                )
            )
        if "HER2" in subtype or (bio and bio.her2_status in ("3+/Positive", "Positive")):
            options.append(
                TreatmentOption(
                    modality="Targeted Therapy + Chemo",
                    regimen="Trastuzumab + Pertuzumab + Taxane (or T-DXd in resistant disease)",
                    intent="Neoadjuvant",
                    guideline_basis="HER2+ Subtype Protocol",
                    priority="Primary",
                )
            )
        if "TNBC" in subtype:
            options.append(
                TreatmentOption(
                    modality="Immunotherapy + Chemo",
                    regimen="Pembrolizumab + Carboplatin/Paclitaxel -> AC",
                    intent="Neoadjuvant",
                    guideline_basis="KEYNOTE-522 / WHO Subtype Guidance",
                    priority="Primary",
                )
            )
        if bio and bio.brca_status in ("BRCA1", "BRCA2"):
            options.append(
                TreatmentOption(
                    modality="Targeted Therapy (PARP)",
                    regimen="Olaparib adjuvant/metastatic (gBRCA1/2+)",
                    intent="Adjuvant",
                    guideline_basis="OlympiA / OlympiAD",
                    priority="Primary",
                )
            )

    elif patient.cancer_type == "cervical":
        if "IA" in stage or "IB1" in stage:
            options.append(
                TreatmentOption(
                    modality="Surgery",
                    regimen="Conization / Radical Hysterectomy + Pelvic LN Assessment",
                    intent="Curative",
                    guideline_basis="WHO / FIGO Early Cervical Cancer",
                    priority="Primary",
                )
            )
        else:
            options.append(
                TreatmentOption(
                    modality="Chemoradiation",
                    regimen="Concurrent Cisplatin + External Beam RT + Brachytherapy",
                    intent="Curative",
                    guideline_basis="FIGO Locally Advanced Standard",
                    priority="Primary",
                )
            )
        if bio and (bio.pdl1_cps or 0) >= 1:
            options.append(
                TreatmentOption(
                    modality="Immunotherapy",
                    regimen="Pembrolizumab + Platinum/Taxane +/- Bevacizumab (if recurrent/metastatic)",
                    intent="Systemic/Palliative",
                    guideline_basis="KEYNOTE-826 (PD-L1 CPS >= 1)",
                    priority="Consider",
                )
            )

    elif patient.cancer_type == "ovarian":
        options.append(
            TreatmentOption(
                modality="Surgery + Chemotherapy",
                regimen="Debulking Surgery (R0 goal) + Carboplatin/Paclitaxel (6 cycles)",
                intent="Curative",
                guideline_basis="FIGO Ovarian Standard",
                priority="Primary",
            )
        )
        if bio and (bio.brca_status in ("BRCA1", "BRCA2") or (bio.hrd_score or 0) >= 42):
            options.append(
                TreatmentOption(
                    modality="Targeted Maintenance",
                    regimen="Olaparib or Niraparib (+/- Bevacizumab) maintenance",
                    intent="Maintenance",
                    guideline_basis="SOLO-1 / PAOLA-1 (BRCA+/HRD+)",
                    priority="Primary",
                )
            )
        else:
            options.append(
                TreatmentOption(
                    modality="Anti-angiogenic / Chemo",
                    regimen="Bevacizumab + Non-platinum cytotoxic (if platinum-resistant)",
                    intent="Systemic/Palliative",
                    guideline_basis="AURELIA / Platinum-Resistant Pathway",
                    priority="Alternative",
                )
            )

    else:  # endometrial
        options.append(
            TreatmentOption(
                modality="Surgery",
                regimen="Total Hysterectomy + BSO + Sentinel Lymph Node Mapping",
                intent="Curative",
                guideline_basis="FIGO 2023 Endometrial",
                priority="Primary",
            )
        )
        if bio and bio.mmr_msi_status and "dmmr" in bio.mmr_msi_status.lower():
            options.append(
                TreatmentOption(
                    modality="Immunotherapy + Chemo",
                    regimen="Dostarlimab or Pembrolizumab + Carboplatin/Paclitaxel",
                    intent="Adjuvant",
                    guideline_basis="RUBY / NRG-GY018 (dMMR/MSI-H)",
                    priority="Primary",
                )
            )
        if bio and bio.her2_status in ("3+/Positive", "Positive"):
            options.append(
                TreatmentOption(
                    modality="Targeted Therapy + Chemo",
                    regimen="Trastuzumab + Carboplatin/Paclitaxel",
                    intent="Adjuvant",
                    guideline_basis="HER2+ Uterine Serous Protocol",
                    priority="Primary",
                )
            )

    notes.append(f"Tailored for {patient.cancer_type.title()} ({stage}, Subtype: {subtype}).")
    notes.append("Discuss at Multidisciplinary Tumor Board (MDT) before finalizing.")

    return TreatmentPlanResponse(
        patient_id=patient.id,
        cancer_type=patient.cancer_type,
        stage=stage,
        molecular_subtype=subtype,
        recommended_options=options,
        multidisciplinary_notes=notes,
        disclaimer=settings.clinical_disclaimer,
    )
