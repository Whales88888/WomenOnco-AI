from app.schemas.foundation import CancerGuideline, CancerType


CANCER_KNOWLEDGE_BASE: dict[CancerType, CancerGuideline] = {
    "breast": CancerGuideline(
        cancer_type="breast",
        display_name="Breast Cancer (Ung thư vú)",
        epidemiology_note=(
            "Most common cancer in women across 164 of 186 countries (WHO 2024). "
            "WHO Global Breast Cancer Initiative (GBCI) targets >=60% early-stage diagnosis, "
            "diagnostic workup within 60 days, and subtype-tailored multimodality therapy."
        ),
        primary_screening=[
            "Mammography (BI-RADS standardized reporting) every 1-2 years from age 40-74",
            "AI-assisted mammography 5-year risk prediction (NCCN v1.2026) & reader-support (EDITH trial) to trigger supplemental MRI/US",
            "Breast MRI + annual mammography for high-risk BRCA1/2 or strong family history",
        ],
        diagnostic_gold_standard="Core needle biopsy with histopathology + IHC (ER, PR, HER2 spectrum: 3+, 2+/ISH-, 1+, Ultralow, 0; Ki-67)",
        staging_system="AJCC 8th Edition TNM (Anatomic + Prognostic Stage)",
        key_biomarkers=[
            "ER / PR (Hormone receptor status)",
            "HER2 spectrum (3+, Low [1+/2+ ISH-], and Ultralow [IHC >0 to <1+] for T-DXd)",
            "Ki-67 proliferation index",
            "Germline BRCA1 / BRCA2",
            "Somatic PIK3CA (Inavolisib/Capivasertib), ESR1 (ctDNA-guided Oral SERDs), TP53, PD-L1 (TNBC)",
            "Serial ctDNA molecular progression & minimal residual disease (MRD)",
        ],
        treatment_modalities=[
            "Surgery (Breast-conserving surgery or Mastectomy + SLNB/ALND)",
            "Radiotherapy (Whole-breast / chest wall / regional nodal)",
            "Endocrine Therapy + CDK4/6i (Ribociclib/Abemaciclib in early & metastatic HR+/HER2-) or Inavolisib+Palbociclib+Fulvestrant (PIK3CA+)",
            "Oral SERDs (Elacestrant / Camizestrant) for ctDNA-detected ESR1-mutant resistance",
            "Anti-HER2 & ADCs: Trastuzumab, Pertuzumab, T-DM1, T-DXd (HER2+, HER2-low, and HER2-ultralow)",
            "Chemotherapy (Anthracyclines, Taxanes, Platinum) + Immunotherapy (Pembrolizumab TNBC) & PARP inhibitors (gBRCA+)",
        ],
        who_guideline_highlights=[
            "WHO GBCI targets <60-day diagnosis-to-treatment initiation and equitable early detection.",
            "2025-2026 NCCN/ASCO updates integrate HER2-ultralow T-DXd (DESTINY-Breast06), Inavolisib (INAVO120), ctDNA ESR1 interception, and AI mammography 5-year risk models.",
        ],
    ),
    "cervical": CancerGuideline(
        cancer_type="cervical",
        display_name="Cervical Cancer (Ung thư cổ tử cung)",
        epidemiology_note=(
            "Highly preventable via HPV vaccination and screening, yet gaps persist in completing "
            "the cascade from positive HPV test to triage and treatment (WHO)."
        ),
        primary_screening=[
            "WHO-recommended primary HPV DNA/mRNA testing starting at age 30 (every 5-10 years)",
            "HPV genotyping triage (HPV16/18 immediate colposcopy vs other HR-HPV triage)",
            "Pap cytology / VIA co-testing or triage where indicated",
        ],
        diagnostic_gold_standard="Colposcopy-directed cervical biopsy / LEEP conization pathology",
        staging_system="FIGO 2018 Cervical Cancer Staging (incorporating imaging & nodal status)",
        key_biomarkers=[
            "High-risk HPV genotype (HPV16, HPV18, HPV31/33/45/52/58)",
            "p16/Ki-67 dual staining",
            "PD-L1 (CPS >= 1 for Pembrolizumab eligibility in recurrent/metastatic)",
            "ctDNA / HPV circulating tumor DNA",
        ],
        treatment_modalities=[
            "Pre-invasive (CIN2/3): Thermal ablation, cryotherapy, or LEEP/LLETZ",
            "Early-stage (IA-IB2): Radical hysterectomy + pelvic lymphadenectomy or fertility-sparing",
            "Locally advanced (IB3-IVA): Concurrent chemoradiation (Cisplatin + EBRT + Brachytherapy)",
            "Recurrent/Metastatic: Platinum/Taxane + Bevacizumab +/- Pembrolizumab (PD-L1+)",
        ],
        who_guideline_highlights=[
            "WHO recommends HPV testing as the primary screening method and updated HPV genotyping guidance in 2026.",
            "Closing the follow-up gap after positive HPV screening is critical to prevent invasive progression.",
        ],
    ),
    "ovarian": CancerGuideline(
        cancer_type="ovarian",
        display_name="Ovarian Cancer (Ung thư buồng trứng)",
        epidemiology_note=(
            "Often diagnosed at advanced stages (FIGO III-IV) due to nonspecific symptoms; "
            "homologous recombination deficiency (HRD) and BRCA1/2 guide maintenance therapy."
        ),
        primary_screening=[
            "No universal general-population screening; targeted surveillance for BRCA1/2 or Lynch carriers",
            "Risk stratification via CA-125 + HE4 (ROMA index) + Transvaginal Ultrasound (O-RADS)",
        ],
        diagnostic_gold_standard="Surgical staging / image-guided core biopsy histopathology (e.g., HGSOC)",
        staging_system="FIGO 2014/2021 Ovarian, Fallopian Tube, and Peritoneal Cancer Staging",
        key_biomarkers=[
            "CA-125 & HE4 (longitudinal kinetics & ROMA)",
            "Germline & Somatic BRCA1 / BRCA2",
            "HRD (Homologous Recombination Deficiency) genomic instability score",
            "TP53 (near-universal in HGSOC), folate receptor alpha (FRalpha)",
        ],
        treatment_modalities=[
            "Primary debulking surgery (PDS) or Neoadjuvant chemotherapy (NACT) + Interval debulking",
            "Platinum-taxane doublet chemotherapy (Carboplatin + Paclitaxel)",
            "Targeted maintenance: PARP inhibitors (Olaparib, Niraparib) for BRCA+/HRD+",
            "Anti-angiogenic therapy: Bevacizumab",
        ],
        who_guideline_highlights=[
            "Universal BRCA1/2 and HRD testing at diagnosis is essential for precision PARP maintenance.",
            "Longitudinal CA-125 + ctDNA tracking helps detect platinum resistance early.",
        ],
    ),
    "endometrial": CancerGuideline(
        cancer_type="endometrial",
        display_name="Endometrial Cancer (Ung thư nội mạc tử cung)",
        epidemiology_note=(
            "Increasing incidence linked to metabolic/hormonal factors; TCGA molecular classification "
            "(POLEmut, MMRd, p53abn, NSMP) transforms risk stratification and immunotherapy selection."
        ),
        primary_screening=[
            "Prompt evaluation of postmenopausal bleeding (PMB) with transvaginal ultrasound (endometrial thickness)",
            "Annual endometrial sampling for Lynch syndrome (MMR) mutation carriers",
        ],
        diagnostic_gold_standard="Endometrial pipelle biopsy or hysteroscopy with D&C histopathology",
        staging_system="FIGO 2023 Molecular-Integrated Endometrial Cancer Staging",
        key_biomarkers=[
            "POLE exonuclease domain mutation (ultramutated, favorable prognosis)",
            "MMR / MSI status (dMMR / MSI-H -> Lynch screening & immunotherapy sensitivity)",
            "TP53 / p53abn (copy-number high, aggressive behavior)",
            "ER / PR hormone receptor expression, HER2 (serous subtype)",
        ],
        treatment_modalities=[
            "Total hysterectomy + bilateral salpingo-oophorectomy + sentinel lymph node mapping",
            "Adjuvant vaginal brachytherapy or pelvic EBRT based on risk & molecular group",
            "Chemotherapy (Carboplatin + Paclitaxel) for high-risk / p53abn / advanced disease",
            "Immunotherapy (Dostarlimab / Pembrolizumab) for dMMR/MSI-H; Lenvatinib + Pembrolizumab for pMMR",
            "Progestin / hormone therapy for fertility-sparing or low-grade ER/PR+ disease",
        ],
        who_guideline_highlights=[
            "Molecular classification (POLEmut, MMRd, p53abn, NSMP) is integrated into modern FIGO staging.",
        ],
    ),
}


def get_all_guidelines() -> list[CancerGuideline]:
    return list(CANCER_KNOWLEDGE_BASE.values())


def get_guideline_by_type(cancer_type: CancerType) -> CancerGuideline:
    return CANCER_KNOWLEDGE_BASE[cancer_type]
