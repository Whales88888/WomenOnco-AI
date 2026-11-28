from typing import Literal
from pydantic import BaseModel, Field


class DrugResponsePrediction(BaseModel):
    regimen_name: str
    drug_class: str
    predicted_response_pct: float = Field(ge=0.0, le=100.0)
    confidence_interval: tuple[float, float]
    match_tier: Literal["Biomarker-Matched", "Guideline-Standard", "Investigational", "Low-Yield"]
    positive_drivers: list[str]
    negative_drivers: list[str]
    safety_considerations: list[str]


class PersonalizedProfileResponse(BaseModel):
    patient_id: int
    patient_code: str
    cancer_type: str
    age: int
    stage: str
    molecular_subtype: str
    genomic_drivers: list[str]
    actionable_biomarkers: list[str]
    prior_treatment_summary: list[str]
    tumor_burden_index: float = Field(ge=0.0, le=10.0)
    immune_sensitivity_score: float = Field(ge=0.0, le=1.0)
    hrd_vulnerability_score: float = Field(ge=0.0, le=1.0)
    drug_predictions: list[DrugResponsePrediction]
    disclaimer: str
