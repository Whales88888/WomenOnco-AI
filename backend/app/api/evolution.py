from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.evolution import (
    MetastasisPredictionResponse,
    RecurrencePredictionResponse,
    ResistancePredictionResponse,
    TumorEvolutionResponse,
)
from app.services import evolution_service, foundation_service


router = APIRouter(prefix="/evolution", tags=["Tier 4: Cancer Evolution & Failure"])


def _require_patient(db: Session, patient_id: int):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient


@router.get("/patients/{patient_id}/resistance", response_model=ResistancePredictionResponse)
def resistance_prediction(patient_id: int, db: Session = Depends(get_db)):
    return evolution_service.predict_treatment_resistance(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/metastasis", response_model=MetastasisPredictionResponse)
def metastasis_prediction(patient_id: int, db: Session = Depends(get_db)):
    return evolution_service.predict_metastasis_risk(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/recurrence", response_model=RecurrencePredictionResponse)
def recurrence_prediction(patient_id: int, db: Session = Depends(get_db)):
    return evolution_service.predict_recurrence_risk(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/tumor-evolution", response_model=TumorEvolutionResponse)
def tumor_evolution(patient_id: int, db: Session = Depends(get_db)):
    return evolution_service.model_tumor_evolution(_require_patient(db, patient_id))
