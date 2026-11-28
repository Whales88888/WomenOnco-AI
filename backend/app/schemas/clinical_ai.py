from typing import Literal
from pydantic import BaseModel, Field


class EarlyDetectionResponse(BaseModel):
    patient_id: int
    cancer_type: str
    risk_score: float = Field(ge=0.0, le=1.0)
    risk_tier: Literal["Low", "Moderate", "High", "Critical"]
    screening_gap_detected: bool
    key_findings: list[str]
    recommended_next_steps: list[str]
    disclaimer: str


class DiagnosisSupportResponse(BaseModel):
    patient_id: int
    cancer_type: str
    suspected_diagnosis: str
    molecular_subtype_impression: str
    diagnostic_confidence: float = Field(ge=0.0, le=1.0)
    biopsy_confirmed: bool
    synthesized_evidence: dict[str, list[str]]
    recommended_workup: list[str]
    disclaimer: str


class StagingSupportResponse(BaseModel):
    patient_id: int
    cancer_type: str
    staging_system: str
    computed_tnm: str | None = None
    computed_figo: str | None = None
    overall_stage: str
    rationale: list[str]
    recorded_stage_match: bool | None = None


class TreatmentOption(BaseModel):
    modality: str
    regimen: str
    intent: Literal["Curative", "Neoadjuvant", "Adjuvant", "Systemic/Palliative", "Maintenance"]
    guideline_basis: str
    priority: Literal["Primary", "Alternative", "Consider"]


class TreatmentPlanResponse(BaseModel):
    patient_id: int
    cancer_type: str
    stage: str
    molecular_subtype: str
    recommended_options: list[TreatmentOption]
    multidisciplinary_notes: list[str]
    disclaimer: str
