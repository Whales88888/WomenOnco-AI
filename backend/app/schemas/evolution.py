from typing import Literal
from pydantic import BaseModel, Field


class ResistancePredictionResponse(BaseModel):
    patient_id: int
    cancer_type: str
    current_or_last_regimen: str
    resistance_probability: float = Field(ge=0.0, le=1.0)
    resistance_risk_tier: Literal["Low", "Moderate", "High", "Imminent"]
    suspected_mechanisms: list[str]
    longitudinal_signals: list[str]
    suggested_monitoring_or_research_next: list[str]
    disclaimer: str


class OrganMetastasisRisk(BaseModel):
    organ: str
    estimated_risk_pct: float = Field(ge=0.0, le=100.0)
    risk_level: Literal["Low", "Moderate", "High"]
    contributing_factors: list[str]


class MetastasisPredictionResponse(BaseModel):
    patient_id: int
    cancer_type: str
    overall_metastatic_risk_pct: float = Field(ge=0.0, le=100.0)
    organ_risks: list[OrganMetastasisRisk]
    disclaimer: str


class RecurrenceHorizon(BaseModel):
    horizon_years: int
    estimated_recurrence_risk_pct: float = Field(ge=0.0, le=100.0)
    recurrence_free_survival_pct: float = Field(ge=0.0, le=100.0)


class RecurrencePredictionResponse(BaseModel):
    patient_id: int
    cancer_type: str
    longitudinal_risk_score: float = Field(ge=0.0, le=1.0)
    risk_category: Literal["Low", "Intermediate", "High"]
    horizons: list[RecurrenceHorizon]
    historical_drivers: list[str]
    disclaimer: str


class EvolutionStageNode(BaseModel):
    step: int
    label: str
    dominant_clone: str
    clonal_fractions: dict[str, float]
    mutation_events: list[str]
    selective_pressure: str
    estimated_resistance_fraction: float


class TumorEvolutionResponse(BaseModel):
    patient_id: int
    cancer_type: str
    baseline_subtype: str
    evolution_trajectory: list[EvolutionStageNode]
    dominant_escape_pathway: str
    disclaimer: str
