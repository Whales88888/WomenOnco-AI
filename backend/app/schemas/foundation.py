from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


CancerType = Literal["breast", "cervical", "ovarian", "endometrial"]


class ScreeningCreate(BaseModel):
    event_date: date
    modality: str
    result_summary: str
    hpv_genotype: str | None = None
    birads_score: int | None = None
    risk_flag: Literal["normal", "intermediate", "high"] = "normal"


class ScreeningRead(ScreeningCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class BiomarkerCreate(BaseModel):
    event_date: date
    er_status: str | None = None
    pr_status: str | None = None
    her2_status: str | None = None
    ki67_pct: float | None = None
    brca_status: str | None = None
    pik3ca_mut: bool = False
    tp53_mut: bool = False
    esr1_mut: bool = False
    mmr_msi_status: str | None = None
    pole_mut: bool = False
    pdl1_cps: float | None = None
    hrd_score: float | None = None
    ca125_u_ml: float | None = None
    he4_pmol_l: float | None = None
    ctdna_vaf_pct: float | None = None


class BiomarkerRead(BiomarkerCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class ImagingCreate(BaseModel):
    event_date: date
    modality: str
    tumor_size_mm: float | None = None
    lymph_nodes_involved: int = 0
    metastasis_sites: list[str] = Field(default_factory=list)
    birads_or_orads: str | None = None
    endometrial_thickness_mm: float | None = None
    findings: str = ""


class ImagingRead(ImagingCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class PathologyCreate(BaseModel):
    event_date: date
    histology: str
    grade: str = "G2"
    margins_status: str = "Negative"
    lymphovascular_invasion: bool = False
    molecular_subtype: str | None = None
    confirmed_by_biopsy: bool = True


class PathologyRead(PathologyCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class DiagnosisCreate(BaseModel):
    event_date: date
    primary_diagnosis: str
    tnm_t: str | None = None
    tnm_n: str | None = None
    tnm_m: str | None = None
    figo_stage: str | None = None
    overall_stage: str
    molecular_subtype: str | None = None


class DiagnosisRead(DiagnosisCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class TreatmentCreate(BaseModel):
    start_date: date
    end_date: date | None = None
    category: Literal[
        "surgery",
        "radiotherapy",
        "chemotherapy",
        "hormone_therapy",
        "targeted_therapy",
        "immunotherapy",
    ]
    regimen_name: str
    line_of_therapy: int = 1
    response: str = "Ongoing"
    adverse_events: str = ""


class TreatmentRead(TreatmentCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class FollowUpCreate(BaseModel):
    event_date: date
    status: str
    ecog_ps: int = 0
    notes: str = ""


class FollowUpRead(FollowUpCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class PatientCreate(BaseModel):
    patient_code: str
    full_name: str
    age: int = Field(ge=18, le=110)
    cancer_type: CancerType
    ethnicity: str = "Asian"
    bmi: float = 22.5
    medical_history: dict = Field(default_factory=dict)
    family_history: dict = Field(default_factory=dict)
    symptoms: list[str] = Field(default_factory=list)
    lifestyle: dict = Field(default_factory=dict)
    menstrual_reproductive_history: dict = Field(default_factory=dict)


class PatientSummary(BaseModel):
    id: int
    patient_code: str
    full_name: str
    age: int
    cancer_type: str
    ethnicity: str
    bmi: float
    created_at: datetime
    latest_stage: str | None = None
    latest_subtype: str | None = None
    latest_status: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PatientDetail(PatientCreate):
    id: int
    created_at: datetime
    screenings: list[ScreeningRead] = Field(default_factory=list)
    biomarkers: list[BiomarkerRead] = Field(default_factory=list)
    imaging_records: list[ImagingRead] = Field(default_factory=list)
    pathology_records: list[PathologyRead] = Field(default_factory=list)
    diagnoses: list[DiagnosisRead] = Field(default_factory=list)
    treatments: list[TreatmentRead] = Field(default_factory=list)
    followups: list[FollowUpRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class TimelineEvent(BaseModel):
    event_date: date
    domain: str
    title: str
    summary: str
    severity: Literal["info", "warning", "critical"] = "info"
    metadata: dict = Field(default_factory=dict)


class PatientTimelineResponse(BaseModel):
    patient_id: int
    patient_code: str
    full_name: str
    cancer_type: str
    total_events: int
    events: list[TimelineEvent]


class CohortSummaryResponse(BaseModel):
    total_patients: int
    by_cancer_type: dict[str, int]
    by_stage: dict[str, int]
    high_risk_screenings: int
    active_treatments: int


class CancerGuideline(BaseModel):
    cancer_type: CancerType
    display_name: str
    epidemiology_note: str
    primary_screening: list[str]
    diagnostic_gold_standard: str
    staging_system: str
    key_biomarkers: list[str]
    treatment_modalities: list[str]
    who_guideline_highlights: list[str]
