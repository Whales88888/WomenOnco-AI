from datetime import date
from sqlalchemy.orm import Session

from app.models.patient import (
    BiomarkerLabRecord,
    DiagnosisStaging,
    FollowUpEvent,
    ImagingRecord,
    PathologyRecord,
    Patient,
    ScreeningRecord,
    TreatmentRecord,
)


def seed_initial_cohort(db: Session) -> int:
    """Seed realistic synthetic women's oncology cohort if database is empty."""
    if db.query(Patient).count() > 0:
        return 0

    patients_data = [
        # 1. Breast - Luminal B / ER+ HER2- with acquired ESR1 mutation & rising ctDNA (Resistance case)
        {
            "patient": Patient(
                patient_code="WO-BR-001",
                full_name="Nguyen Thi Lan",
                age=52,
                cancer_type="breast",
                ethnicity="Vietnamese",
                bmi=23.4,
                medical_history={"hypertension": False, "diabetes": False},
                family_history={"breast_cancer_first_degree": True},
                symptoms=["Palpable right breast lump", "Mild skin dimpling"],
                lifestyle={"smoking": "never", "exercise": "moderate"},
                menstrual_reproductive_history={"menarche_age": 12, "menopause_status": "Postmenopausal", "parity": 2},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2024, 1, 15),
                    modality="Mammography",
                    result_summary="Irregular spiculated mass right UOQ, BI-RADS 5",
                    birads_score=5,
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2024, 2, 1),
                    er_status="Positive",
                    pr_status="Positive",
                    her2_status="1+",
                    ki67_pct=28.0,
                    brca_status="WT",
                    pik3ca_mut=True,
                    esr1_mut=False,
                    ctdna_vaf_pct=0.9,
                ),
                BiomarkerLabRecord(
                    event_date=date(2025, 4, 10),
                    er_status="Positive",
                    pr_status="Negative",
                    her2_status="1+",
                    ki67_pct=34.0,
                    brca_status="WT",
                    pik3ca_mut=True,
                    esr1_mut=True,
                    ctdna_vaf_pct=3.4,
                ),
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2024, 1, 22),
                    modality="Breast_MRI",
                    tumor_size_mm=32.0,
                    lymph_nodes_involved=2,
                    metastasis_sites=[],
                    birads_or_orads="BI-RADS 5",
                    findings="3.2 cm irregular enhancing mass with 2 suspicious ipsilateral axillary nodes",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2024, 2, 1),
                    histology="Invasive Ductal Carcinoma (IDC)",
                    grade="G2",
                    margins_status="Negative",
                    lymphovascular_invasion=True,
                    molecular_subtype="Luminal B",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2024, 2, 5),
                    primary_diagnosis="Right Breast Invasive Ductal Carcinoma",
                    tnm_t="T2",
                    tnm_n="N1",
                    tnm_m="M0",
                    overall_stage="Stage IIB",
                    molecular_subtype="Luminal B",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2024, 2, 20),
                    end_date=date(2024, 3, 15),
                    category="surgery",
                    regimen_name="Right Mastectomy + SLNB/ALND",
                    line_of_therapy=1,
                    response="CR",
                ),
                TreatmentRecord(
                    start_date=date(2024, 4, 10),
                    end_date=date(2025, 4, 1),
                    category="hormone_therapy",
                    regimen_name="Letrozole + Ribociclib (CDK4/6i)",
                    line_of_therapy=1,
                    response="SD",
                    adverse_events="Grade 2 neutropenia",
                ),
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 4, 12),
                    status="Progression",
                    ecog_ps=1,
                    notes="Rising ctDNA VAF (0.9% -> 3.4%) and emerging ESR1 D538G mutation.",
                )
            ],
        },
        # 2. Breast - TNBC BRCA1+ (High immunotherapy / PARP candidate)
        {
            "patient": Patient(
                patient_code="WO-BR-002",
                full_name="Tran Minh Anh",
                age=38,
                cancer_type="breast",
                ethnicity="Vietnamese",
                bmi=21.0,
                medical_history={},
                family_history={"ovarian_cancer_aunt": True, "brca1_known": True},
                symptoms=["Rapidly growing left breast mass"],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 13, "menopause_status": "Premenopausal", "parity": 1},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2025, 1, 8),
                    modality="Mammography",
                    result_summary="Dense breast with 28mm oval mass, BI-RADS 4C",
                    birads_score=4,
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2025, 1, 20),
                    er_status="Negative",
                    pr_status="Negative",
                    her2_status="0",
                    ki67_pct=65.0,
                    brca_status="BRCA1",
                    tp53_mut=True,
                    pdl1_cps=18.0,
                    hrd_score=58.0,
                    ctdna_vaf_pct=2.1,
                )
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2025, 1, 18),
                    modality="Breast_MRI",
                    tumor_size_mm=29.0,
                    lymph_nodes_involved=1,
                    metastasis_sites=[],
                    birads_or_orads="BI-RADS 5",
                    findings="2.9 cm rim-enhancing mass with 1 left axillary node",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2025, 1, 20),
                    histology="Invasive Ductal Carcinoma, High Grade",
                    grade="G3",
                    margins_status="Pending",
                    lymphovascular_invasion=True,
                    molecular_subtype="TNBC",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2025, 1, 25),
                    primary_diagnosis="Triple-Negative Breast Cancer (gBRCA1+)",
                    tnm_t="T2",
                    tnm_n="N1",
                    tnm_m="M0",
                    overall_stage="Stage IIB",
                    molecular_subtype="TNBC",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2025, 2, 1),
                    category="immunotherapy",
                    regimen_name="Pembrolizumab + Carboplatin/Paclitaxel (KEYNOTE-522)",
                    line_of_therapy=1,
                    response="Ongoing",
                )
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 3, 15),
                    status="Stable",
                    ecog_ps=0,
                    notes="Clinical tumor shrinkage noted on neoadjuvant chemo-immunotherapy.",
                )
            ],
        },
        # 3. Cervical - HPV16+ with screening follow-up gap -> Locally Advanced FIGO IIB
        {
            "patient": Patient(
                patient_code="WO-CV-001",
                full_name="Le Thi Huong",
                age=44,
                cancer_type="cervical",
                ethnicity="Vietnamese",
                bmi=22.0,
                medical_history={"hpv_vaccine": False},
                family_history={},
                symptoms=["Postcoital bleeding", "Pelvic discomfort"],
                lifestyle={"smoking": "former"},
                menstrual_reproductive_history={"menarche_age": 14, "menopause_status": "Premenopausal", "parity": 3},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2023, 6, 10),
                    modality="HPV_Testing",
                    result_summary="HPV16 positive, referred for colposcopy (missed initial appointment)",
                    hpv_genotype="HPV16",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2024, 11, 5),
                    pdl1_cps=12.0,
                    pik3ca_mut=True,
                    ctdna_vaf_pct=1.8,
                )
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2024, 11, 2),
                    modality="Pelvic_MRI",
                    tumor_size_mm=44.0,
                    lymph_nodes_involved=1,
                    metastasis_sites=[],
                    findings="4.4 cm cervical mass with early parametrial invasion and 1 pelvic LN",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2024, 11, 5),
                    histology="Squamous Cell Carcinoma (SCC) of Cervix",
                    grade="G2",
                    margins_status="N/A",
                    lymphovascular_invasion=True,
                    molecular_subtype="HPV16-driven SCC",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2024, 11, 10),
                    primary_diagnosis="Locally Advanced Cervical Squamous Cell Carcinoma",
                    figo_stage="IIB",
                    overall_stage="Stage IIB",
                    molecular_subtype="HPV16-driven SCC",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2024, 11, 20),
                    end_date=date(2025, 1, 15),
                    category="radiotherapy",
                    regimen_name="Concurrent Chemoradiation (Cisplatin + EBRT + Brachytherapy)",
                    line_of_therapy=1,
                    response="CR",
                )
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 4, 1),
                    status="NED",
                    ecog_ps=0,
                    notes="Complete metabolic response on post-CCRT PET-CT.",
                )
            ],
        },
        # 4. Cervical - Early screening triage case (HPV18+, CIN3 / Stage IA1)
        {
            "patient": Patient(
                patient_code="WO-CV-002",
                full_name="Pham Ngoc Mai",
                age=34,
                cancer_type="cervical",
                ethnicity="Vietnamese",
                bmi=20.4,
                medical_history={"hpv_vaccine": False},
                family_history={},
                symptoms=[],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 13, "menopause_status": "Premenopausal", "parity": 1},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2025, 2, 12),
                    modality="HPV_Testing",
                    result_summary="HPV18 positive on WHO primary HPV genotyping screen; HSIL on triage cytology",
                    hpv_genotype="HPV18",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2025, 2, 20),
                    pdl1_cps=2.0,
                    ctdna_vaf_pct=0.1,
                )
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2025, 2, 22),
                    modality="Pelvic_MRI",
                    tumor_size_mm=4.0,
                    lymph_nodes_involved=0,
                    metastasis_sites=[],
                    findings="No macroscopic stromal mass or nodal involvement",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2025, 2, 20),
                    histology="Microinvasive Adenocarcinoma (LEEP)",
                    grade="G1",
                    margins_status="Negative",
                    lymphovascular_invasion=False,
                    molecular_subtype="HPV18-driven Adenocarcinoma",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2025, 2, 25),
                    primary_diagnosis="Early Cervical Adenocarcinoma",
                    figo_stage="IA1",
                    overall_stage="Stage IA1",
                    molecular_subtype="HPV18-driven Adenocarcinoma",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2025, 3, 5),
                    end_date=date(2025, 3, 5),
                    category="surgery",
                    regimen_name="Conization / Simple Hysterectomy",
                    line_of_therapy=1,
                    response="CR",
                )
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 4, 20),
                    status="NED",
                    ecog_ps=0,
                    notes="Margins clear; scheduled for 6-month HPV co-test.",
                )
            ],
        },
        # 5. Ovarian - HGSOC BRCA2+ Stage IIIC (HRD+, PARP sensitive, rising CA-125 watch)
        {
            "patient": Patient(
                patient_code="WO-OV-001",
                full_name="Hoang Thi Thu",
                age=58,
                cancer_type="ovarian",
                ethnicity="Vietnamese",
                bmi=24.8,
                medical_history={},
                family_history={"breast_cancer_sister": True},
                symptoms=["Abdominal bloating", "Early satiety", "Ascites"],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 12, "menopause_status": "Postmenopausal", "parity": 1},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2024, 3, 2),
                    modality="CA125_Transvaginal_US",
                    result_summary="O-RADS 5 complex adnexal mass with ascites; CA-125 680 U/mL",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2024, 3, 15),
                    brca_status="BRCA2",
                    tp53_mut=True,
                    hrd_score=64.0,
                    ca125_u_ml=680.0,
                    he4_pmol_l=420.0,
                    ctdna_vaf_pct=4.2,
                ),
                BiomarkerLabRecord(
                    event_date=date(2025, 2, 10),
                    brca_status="BRCA2",
                    tp53_mut=True,
                    hrd_score=64.0,
                    ca125_u_ml=48.0,
                    he4_pmol_l=95.0,
                    ctdna_vaf_pct=0.4,
                ),
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2024, 3, 10),
                    modality="CT_CAP",
                    tumor_size_mm=65.0,
                    lymph_nodes_involved=2,
                    metastasis_sites=["Peritoneum"],
                    birads_or_orads="O-RADS 5",
                    findings="Bilateral adnexal masses, omental caking, moderate ascites",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2024, 3, 25),
                    histology="High-Grade Serous Ovarian Carcinoma (HGSOC)",
                    grade="G3",
                    margins_status="R0 Debulking",
                    lymphovascular_invasion=True,
                    molecular_subtype="BRCA2-mutated HRD+",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2024, 3, 28),
                    primary_diagnosis="High-Grade Serous Ovarian Carcinoma",
                    figo_stage="IIIC",
                    overall_stage="Stage IIIC",
                    molecular_subtype="BRCA2-mutated HRD+",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2024, 3, 25),
                    end_date=date(2024, 3, 25),
                    category="surgery",
                    regimen_name="Primary Debulking Surgery (R0)",
                    line_of_therapy=1,
                    response="CR",
                ),
                TreatmentRecord(
                    start_date=date(2024, 4, 15),
                    end_date=date(2024, 9, 10),
                    category="chemotherapy",
                    regimen_name="Carboplatin + Paclitaxel (6 cycles)",
                    line_of_therapy=1,
                    response="CR",
                ),
                TreatmentRecord(
                    start_date=date(2024, 10, 1),
                    category="targeted_therapy",
                    regimen_name="Olaparib Maintenance (PARP inhibitor)",
                    line_of_therapy=1,
                    response="Ongoing",
                ),
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 2, 12),
                    status="Stable",
                    ecog_ps=0,
                    notes="CA-125 declined from 680 to 48 U/mL; continuing Olaparib maintenance.",
                )
            ],
        },
        # 6. Ovarian - Platinum-resistant HGSOC (BRCA WT, HRD-low, rising CA-125 & ctDNA)
        {
            "patient": Patient(
                patient_code="WO-OV-002",
                full_name="Vo Thi Kim Chi",
                age=63,
                cancer_type="ovarian",
                ethnicity="Vietnamese",
                bmi=25.2,
                medical_history={"hypertension": True},
                family_history={},
                symptoms=["Pelvic pain", "Recurrent ascites"],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 13, "menopause_status": "Postmenopausal", "parity": 2},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2023, 8, 5),
                    modality="CA125_Transvaginal_US",
                    result_summary="O-RADS 5 pelvic mass; CA-125 940 U/mL",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2023, 8, 20),
                    brca_status="WT",
                    tp53_mut=True,
                    hrd_score=22.0,
                    ca125_u_ml=940.0,
                    he4_pmol_l=510.0,
                    ctdna_vaf_pct=3.1,
                ),
                BiomarkerLabRecord(
                    event_date=date(2025, 1, 15),
                    brca_status="WT",
                    tp53_mut=True,
                    hrd_score=22.0,
                    ca125_u_ml=410.0,
                    he4_pmol_l=290.0,
                    ctdna_vaf_pct=5.2,
                ),
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2025, 1, 12),
                    modality="CT_CAP",
                    tumor_size_mm=48.0,
                    lymph_nodes_involved=3,
                    metastasis_sites=["Peritoneum", "Liver"],
                    birads_or_orads="O-RADS 5",
                    findings="Peritoneal implants and new 2.1 cm hepatic capsular lesion",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2023, 8, 25),
                    histology="High-Grade Serous Ovarian Carcinoma (HGSOC)",
                    grade="G3",
                    margins_status="R1",
                    lymphovascular_invasion=True,
                    molecular_subtype="HRD-proficient TP53-mut",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2023, 8, 28),
                    primary_diagnosis="Recurrent Platinum-Resistant Ovarian Carcinoma",
                    figo_stage="IVB",
                    overall_stage="Stage IVB",
                    molecular_subtype="HRD-proficient TP53-mut",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2023, 9, 10),
                    end_date=date(2024, 2, 15),
                    category="chemotherapy",
                    regimen_name="Carboplatin + Paclitaxel",
                    line_of_therapy=1,
                    response="PR",
                ),
                TreatmentRecord(
                    start_date=date(2024, 7, 1),
                    end_date=date(2024, 12, 20),
                    category="chemotherapy",
                    regimen_name="Carboplatin + Liposomal Doxorubicin",
                    line_of_therapy=2,
                    response="PD",
                ),
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 1, 18),
                    status="Progression",
                    ecog_ps=1,
                    notes="Platinum-resistant progression within 6 months; hepatic metastasis.",
                )
            ],
        },
        # 7. Endometrial - dMMR/MSI-H Stage IIIC1 (Immunotherapy candidate)
        {
            "patient": Patient(
                patient_code="WO-EN-001",
                full_name="Dang Thi Thanh",
                age=57,
                cancer_type="endometrial",
                ethnicity="Vietnamese",
                bmi=29.5,
                medical_history={"diabetes": True, "hypertension": True},
                family_history={"colon_cancer_brother": True, "lynch_suspected": True},
                symptoms=["Postmenopausal bleeding"],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 11, "menopause_status": "Postmenopausal", "parity": 0},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2024, 10, 5),
                    modality="Transvaginal_US",
                    result_summary="Endometrial thickness 16mm with irregular vascularity",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2024, 10, 18),
                    er_status="Positive",
                    pr_status="Positive",
                    her2_status="0",
                    mmr_msi_status="dMMR/MSI-H",
                    tp53_mut=False,
                    pole_mut=False,
                    pdl1_cps=25.0,
                    ctdna_vaf_pct=1.6,
                )
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2024, 10, 22),
                    modality="Pelvic_MRI",
                    tumor_size_mm=38.0,
                    lymph_nodes_involved=2,
                    metastasis_sites=[],
                    endometrial_thickness_mm=16.0,
                    findings=">50% myometrial invasion with 2 enlarged pelvic lymph nodes",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2024, 10, 18),
                    histology="Endometrioid Adenocarcinoma",
                    grade="G2",
                    margins_status="Negative",
                    lymphovascular_invasion=True,
                    molecular_subtype="MMRd",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2024, 11, 1),
                    primary_diagnosis="Endometrial Endometrioid Carcinoma (MMRd/MSI-H)",
                    figo_stage="IIIC1",
                    overall_stage="Stage IIIC1",
                    molecular_subtype="MMRd",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2024, 11, 5),
                    end_date=date(2024, 11, 5),
                    category="surgery",
                    regimen_name="Total Hysterectomy + BSO + Sentinel LN Mapping",
                    line_of_therapy=1,
                    response="CR",
                ),
                TreatmentRecord(
                    start_date=date(2024, 12, 1),
                    category="immunotherapy",
                    regimen_name="Dostarlimab + Carboplatin/Paclitaxel",
                    line_of_therapy=1,
                    response="Ongoing",
                ),
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 3, 10),
                    status="Stable",
                    ecog_ps=0,
                    notes="Tolerating Dostarlimab + chemo well; ctDNA trending down.",
                )
            ],
        },
        # 8. Endometrial - p53abn / HER2+ Serous Stage IA (High-risk molecular group)
        {
            "patient": Patient(
                patient_code="WO-EN-002",
                full_name="Bui Thi Hoa",
                age=67,
                cancer_type="endometrial",
                ethnicity="Vietnamese",
                bmi=24.1,
                medical_history={"hypertension": True},
                family_history={},
                symptoms=["Postmenopausal spotting"],
                lifestyle={"smoking": "never"},
                menstrual_reproductive_history={"menarche_age": 13, "menopause_status": "Postmenopausal", "parity": 2},
            ),
            "screenings": [
                ScreeningRecord(
                    event_date=date(2025, 1, 5),
                    modality="Transvaginal_US",
                    result_summary="Endometrial thickness 11mm in postmenopausal patient",
                    risk_flag="high",
                )
            ],
            "biomarkers": [
                BiomarkerLabRecord(
                    event_date=date(2025, 1, 14),
                    er_status="Negative",
                    pr_status="Negative",
                    her2_status="3+/Positive",
                    tp53_mut=True,
                    mmr_msi_status="pMMR/MSS",
                    pole_mut=False,
                    ctdna_vaf_pct=1.1,
                )
            ],
            "imaging": [
                ImagingRecord(
                    event_date=date(2025, 1, 18),
                    modality="Pelvic_MRI",
                    tumor_size_mm=22.0,
                    lymph_nodes_involved=0,
                    metastasis_sites=[],
                    endometrial_thickness_mm=11.0,
                    findings="Confined to inner half of myometrium, no nodal enlargement",
                )
            ],
            "pathology": [
                PathologyRecord(
                    event_date=date(2025, 1, 14),
                    histology="Uterine Serous Carcinoma",
                    grade="G3",
                    margins_status="Negative",
                    lymphovascular_invasion=False,
                    molecular_subtype="p53abn",
                    confirmed_by_biopsy=True,
                )
            ],
            "diagnoses": [
                DiagnosisStaging(
                    event_date=date(2025, 1, 22),
                    primary_diagnosis="Uterine Serous Carcinoma (p53abn / HER2+)",
                    figo_stage="IAm_p53abn",
                    overall_stage="Stage IC (FIGO 2023 p53abn)",
                    molecular_subtype="p53abn",
                )
            ],
            "treatments": [
                TreatmentRecord(
                    start_date=date(2025, 2, 1),
                    end_date=date(2025, 2, 1),
                    category="surgery",
                    regimen_name="Total Hysterectomy + BSO + Omentectomy",
                    line_of_therapy=1,
                    response="CR",
                )
            ],
            "followups": [
                FollowUpEvent(
                    event_date=date(2025, 3, 1),
                    status="NED",
                    ecog_ps=0,
                    notes="Evaluated for adjuvant Carboplatin/Paclitaxel + Trastuzumab.",
                )
            ],
        },
    ]

    for item in patients_data:
        p = item["patient"]
        p.screenings = item["screenings"]
        p.biomarkers = item["biomarkers"]
        p.imaging_records = item["imaging"]
        p.pathology_records = item["pathology"]
        p.diagnoses = item["diagnoses"]
        p.treatments = item["treatments"]
        p.followups = item["followups"]
        db.add(p)

    db.commit()
    return len(patients_data)
