from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.frontier import (
    DigitalTwinSimulationResponse,
    DigitalTwinState,
    FutureInventionsResponse,
    HypothesisGenerationResponse,
    SimulationRequest,
)
from app.services import foundation_service, frontier_service


router = APIRouter(prefix="/frontier", tags=["Tier 5: Frontier Cancer Research"])


def _require_patient(db: Session, patient_id: int):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient


@router.get("/patients/{patient_id}/digital-twin", response_model=DigitalTwinState)
def get_digital_twin(patient_id: int, db: Session = Depends(get_db)):
    return frontier_service.build_digital_twin(_require_patient(db, patient_id))


@router.post("/patients/{patient_id}/simulate", response_model=DigitalTwinSimulationResponse)
def simulate_digital_twin(
    patient_id: int,
    payload: SimulationRequest = SimulationRequest(),
    db: Session = Depends(get_db),
):
    return frontier_service.simulate_digital_twin(_require_patient(db, patient_id), payload)


@router.get("/patients/{patient_id}/future-inventions", response_model=FutureInventionsResponse)
def get_future_inventions(patient_id: int, db: Session = Depends(get_db)):
    return frontier_service.build_future_inventions(_require_patient(db, patient_id))


@router.get("/hypotheses", response_model=HypothesisGenerationResponse)
def generate_hypotheses(db: Session = Depends(get_db)):
    return frontier_service.generate_cohort_hypotheses(db)
