from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.precision import PersonalizedProfileResponse
from app.services import foundation_service, precision_service


router = APIRouter(prefix="/precision", tags=["Tier 3: Precision Oncology"])


@router.get("/patients/{patient_id}/profile", response_model=PersonalizedProfileResponse)
def get_precision_profile(patient_id: int, db: Session = Depends(get_db)):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return precision_service.build_precision_profile(patient)
