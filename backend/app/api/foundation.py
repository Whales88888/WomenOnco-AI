from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import record_audit_event, require_roles
from app.schemas.foundation import (
    BiomarkerCreate,
    BiomarkerRead,
    CancerGuideline,
    CancerType,
    CohortSummaryResponse,
    DiagnosisCreate,
    DiagnosisRead,
    FollowUpCreate,
    FollowUpRead,
    ImagingCreate,
    ImagingRead,
    PathologyCreate,
    PathologyRead,
    PatientCreate,
    PatientDetail,
    PatientSummary,
    PatientTimelineResponse,
    ScreeningCreate,
    ScreeningRead,
    TreatmentCreate,
    TreatmentRead,
)
from app.services import foundation_service, knowledge_base


router = APIRouter(prefix="/foundation", tags=["Tier 1: Cancer Foundation"])


def _require_patient(db: Session, patient_id: int):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient


@router.get("/cohort/summary", response_model=CohortSummaryResponse)
def cohort_summary(db: Session = Depends(get_db)):
    return foundation_service.get_cohort_summary(db)


@router.get("/knowledge-base", response_model=list[CancerGuideline])
def list_guidelines():
    return knowledge_base.get_all_guidelines()


@router.get("/knowledge-base/{cancer_type}", response_model=CancerGuideline)
def get_guideline(cancer_type: CancerType):
    return knowledge_base.get_guideline_by_type(cancer_type)


@router.get("/patients", response_model=list[PatientSummary])
def list_patients(
    cancer_type: CancerType | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return foundation_service.list_patients(db, cancer_type=cancer_type)


@router.post("/patients", response_model=PatientDetail, status_code=201)
def create_patient(
    payload: PatientCreate,
    actor: dict = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    from app.models.patient import Patient

    if db.query(Patient).filter(Patient.patient_code == payload.patient_code).first():
        raise HTTPException(status_code=409, detail=f"Patient code {payload.patient_code} already exists")
    created = foundation_service.create_patient(db, payload)
    record_audit_event(db, actor, "CREATE_PATIENT", "Patient", created.id, f"Created {created.patient_code} ({created.cancer_type})")
    return created


@router.post("/patients/import-csv", status_code=201)
def import_cohort_csv(
    payload: dict,
    actor: dict = Depends(require_roles("doctor", "researcher")),
    db: Session = Depends(get_db),
):
    csv_text = payload.get("csv_text", "")
    if not csv_text.strip():
        raise HTTPException(status_code=400, detail="csv_text is required")
    res = foundation_service.import_patients_from_csv(db, csv_text)
    record_audit_event(db, actor, "IMPORT_COHORT_CSV", "Cohort", "bulk", f"Imported {res['imported_count']} patients")
    return res


@router.get("/patients/{patient_id}", response_model=PatientDetail)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return _require_patient(db, patient_id)


@router.get("/patients/{patient_id}/timeline", response_model=PatientTimelineResponse)
def get_patient_timeline(patient_id: int, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.build_patient_timeline(patient)


@router.post("/patients/{patient_id}/screenings", response_model=ScreeningRead, status_code=201)
def add_screening(patient_id: int, payload: ScreeningCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_screening(db, patient, payload)


@router.post("/patients/{patient_id}/biomarkers", response_model=BiomarkerRead, status_code=201)
def add_biomarker(patient_id: int, payload: BiomarkerCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_biomarker(db, patient, payload)


@router.post("/patients/{patient_id}/imaging", response_model=ImagingRead, status_code=201)
def add_imaging(patient_id: int, payload: ImagingCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_imaging(db, patient, payload)


@router.post("/patients/{patient_id}/pathology", response_model=PathologyRead, status_code=201)
def add_pathology(patient_id: int, payload: PathologyCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_pathology(db, patient, payload)


@router.post("/patients/{patient_id}/diagnoses", response_model=DiagnosisRead, status_code=201)
def add_diagnosis(patient_id: int, payload: DiagnosisCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_diagnosis(db, patient, payload)


@router.post("/patients/{patient_id}/treatments", response_model=TreatmentRead, status_code=201)
def add_treatment(patient_id: int, payload: TreatmentCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_treatment(db, patient, payload)


@router.post("/patients/{patient_id}/followups", response_model=FollowUpRead, status_code=201)
def add_followup(patient_id: int, payload: FollowUpCreate, db: Session = Depends(get_db)):
    patient = _require_patient(db, patient_id)
    return foundation_service.add_followup(db, patient, payload)
