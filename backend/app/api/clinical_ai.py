from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.clinical_ai import (
    DiagnosisSupportResponse,
    EarlyDetectionResponse,
    StagingSupportResponse,
    TreatmentPlanResponse,
)
from app.services import clinical_ai_service, foundation_service


router = APIRouter(prefix="/clinical-ai", tags=["Tier 2: Clinical AI"])


def _require_patient(db: Session, patient_id: int):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient


@router.get("/patients/{patient_id}/early-detection", response_model=EarlyDetectionResponse)
def early_detection(patient_id: int, db: Session = Depends(get_db)):
    return clinical_ai_service.run_early_detection(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/diagnosis-support", response_model=DiagnosisSupportResponse)
def diagnosis_support(patient_id: int, db: Session = Depends(get_db)):
    return clinical_ai_service.run_diagnosis_support(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/staging-support", response_model=StagingSupportResponse)
def staging_support(patient_id: int, db: Session = Depends(get_db)):
    return clinical_ai_service.run_staging_support(_require_patient(db, patient_id))


@router.get("/patients/{patient_id}/treatment-management", response_model=TreatmentPlanResponse)
def treatment_management(patient_id: int, db: Session = Depends(get_db)):
    return clinical_ai_service.run_treatment_management(_require_patient(db, patient_id))
