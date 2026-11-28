from typing import Literal
from pydantic import BaseModel, Field


class DigitalTwinState(BaseModel):
    patient_id: int
    patient_code: str
    cancer_type: str
    tumor_burden_cells_log10: float
    proliferation_rate_per_week: float
    clonal_heterogeneity_index: float = Field(ge=0.0, le=1.0)
    immune_infiltration_score: float = Field(ge=0.0, le=1.0)
    hypoxia_angiogenesis_index: float = Field(ge=0.0, le=1.0)
    baseline_resistant_clone_pct: float = Field(ge=0.0, le=100.0)
    key_parameters: dict[str, float | str | bool]


class SimulationRequest(BaseModel):
    scenarios: list[str] = Field(
        default_factory=lambda: [
            "No Treatment (Natural Progression)",
            "Standard Chemotherapy",
            "Targeted Therapy (Biomarker-Matched)",
            "Immunotherapy",
            "Radiotherapy",
            "Combination (Targeted + Immunotherapy)",
        ]
    )
    weeks: int = Field(default=24, ge=4, le=52)


class SimulationTrajectoryPoint(BaseModel):
    week: int
    tumor_burden_pct_of_baseline: float
    resistant_clone_pct: float


class SimulatedScenarioResult(BaseModel):
    scenario_name: str
    modality: str
    week_end_tumor_burden_pct: float
    best_response_pct_reduction: float
    predicted_recist_category: Literal["CR", "PR", "SD", "PD"]
    resistance_emergence_week: int | None = None
    trajectory: list[SimulationTrajectoryPoint]


class DigitalTwinSimulationResponse(BaseModel):
    twin_state: DigitalTwinState
    horizon_weeks: int
    scenarios: list[SimulatedScenarioResult]
    optimal_research_scenario: str
    disclaimer: str


class ResearchHypothesis(BaseModel):
    hypothesis_id: str
    title: str
    cancer_type: str
    pattern_description: str
    target_outcome: str
    cohort_support_count: int
    cohort_total_evaluated: int
    outcome_rate_in_pattern_pct: float
    baseline_outcome_rate_pct: float
    enrichment_lift: float
    statistical_signal: Literal["Strong", "Moderate", "Exploratory"]
    suggested_validation_study: str


class HypothesisGenerationResponse(BaseModel):
    total_patients_analyzed: int
    hypotheses_generated: int
    hypotheses: list[ResearchHypothesis]
    disclaimer: str


class FutureInventionPrototype(BaseModel):
    invention_id: str
    title: str
    category: str
    readiness_level: Literal["Research Prototype", "Clinical Validation", "Emerging SaMD"]
    clinical_gap_addressed: str
    personalized_patient_output: str
    how_it_helps_women: str


class FutureInventionsResponse(BaseModel):
    patient_id: int
    patient_code: str
    cancer_type: str
    inventions: list[FutureInventionPrototype]
    disclaimer: str
