import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import DEMO_USERS, issue_token, record_audit_event, require_roles
from app.models.audit import AuditLog
from app.services import (
    alert_engine_service,
    fhir_service,
    foundation_service,
    ml_engine,
    patient_companion_service,
    trial_matcher_service,
    tumor_board_service,
    imaging_ai_service,
    telehealth_service,
    chatbot_service,
    dicom_service,
    wearable_service,
    xai_service,
    digital_twin_service,
    fhir_subscription_service,
)

router = APIRouter(tags=["Clinical Ops, FHIR, Companion & MDT & Imaging & Telehealth & AI"])

class TokenRequest(BaseModel):
    role: str = "doctor"

@router.post("/auth/token")
def create_role_token(payload: TokenRequest):
    if payload.role not in DEMO_USERS:
        raise HTTPException(status_code=400, detail="Role must be one of: doctor, researcher, patient")
    user = DEMO_USERS[payload.role]
    return {
        "access_token": issue_token(user["username"], user["role"]),
        "token_type": "bearer",
        "user": user,
    }

@router.get("/audit/logs")
def list_audit_logs(
    limit: int = 50,
    actor: dict = Depends(require_roles("doctor", "researcher")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 200)).all()
    return [
        {
            "id": l.id,
            "timestamp": l.timestamp.isoformat(),
            "actor_username": l.actor_username,
            "actor_role": l.actor_role,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details,
        }
        for l in logs
    ]

@router.get("/companion/patients/{patient_id}")
def get_patient_companion(patient_id: int, db: Session = Depends(get_db)):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return patient_companion_service.build_patient_companion_guide(patient)

@router.get("/interop/fhir/patients/{patient_id}")
def export_fhir_bundle(
    patient_id: int,
    actor: dict = Depends(require_roles("doctor", "researcher", "patient")),
    db: Session = Depends(get_db),
):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    record_audit_event(db, actor, "EXPORT_FHIR", "Patient", patient_id, f"Exported FHIR R4 bundle for {patient.patient_code}")
    return fhir_service.export_patient_fhir_bundle(patient)

@router.post("/interop/fhir/import", status_code=201)
def import_fhir_bundle(
    bundle: dict,
    actor: dict = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    try:
        patient = fhir_service.import_patient_fhir_bundle(db, bundle)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    record_audit_event(db, actor, "IMPORT_FHIR", "Patient", patient.id, f"Imported FHIR R4 bundle as {patient.patient_code}")
    return {"status": "imported", "patient_id": patient.id, "patient_code": patient.patient_code}

@router.post("/frontier/ml/train")
def train_ml_model(
    actor: dict = Depends(require_roles("doctor", "researcher")),
    db: Session = Depends(get_db),
):
    res = ml_engine.train_cohort_risk_model(db)
    record_audit_event(db, actor, "TRAIN_ML_MODEL", "CohortML", "progression_risk", f"Samples: {res.get('trained_samples', 0)}")
    return res

@router.get("/frontier/ml/patients/{patient_id}/risk")
def predict_ml_risk(patient_id: int, db: Session = Depends(get_db)):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    base = ml_engine.predict_ml_progression_risk(patient)
    # Add XAI explanation
    explanation = xai_service.explain_prediction(patient)
    base["explanation"] = explanation
    return base

@router.get("/clinical-ai/alerts/cohort")
def get_cohort_alerts(db: Session = Depends(get_db)):
    return alert_engine_service.scan_cohort_clinical_alerts(db)

@router.get("/precision/patients/{patient_id}/clinical-trials")
def get_matched_clinical_trials(patient_id: int, db: Session = Depends(get_db)):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return trial_matcher_service.match_clinical_trials(patient)

# MDT report endpoint
@router.get("/mdt/report/{patient_id}", response_class=HTMLResponse)
def get_mdt_report(patient_id: int, db: Session = Depends(get_db)):
    patient = foundation_service.get_patient_or_none(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    report = tumor_board_service.generate_tumor_board_report(patient)
    html = tumor_board_service.render_tumor_board_html(report)
    return HTMLResponse(content=html, media_type="text/html")

# Imaging risk endpoint (already exists, kept for compatibility)
class ImagingRequest(BaseModel):
    pixels_2d: list[list[float]]
    modality: str | None = "Mammography"
    patient_age: int | None = 50

@router.post("/imaging/risk")
def analyze_imaging(request: ImagingRequest):
    """Return radiomics risk analysis for a 2‑D grayscale pixel matrix."""
    return imaging_ai_service.analyze_grayscale_radiomics(
        request.pixels_2d, modality=request.modality or "Mammography", patient_age=request.patient_age or 50
    )

# Tele‑health room endpoint – returns a simple placeholder URL
@router.get("/tele/room/{patient_id}")
def get_tele_room(patient_id: int):
    # In a real deployment this would create a WebRTC signaling room.
    # Here we return a static demo page that could host a simple WebRTC demo.
    return {"room_url": f"/static/tele_demo.html?patient={patient_id}"}

# Chat assistant endpoint – echo LLM placeholder
class ChatRequest(BaseModel):
    patient_id: int
    question: str

@router.post("/assistant/chat")
def chat_assistant(req: ChatRequest):
    # Placeholder – in production call Gemini/ChatGPT.
    answer = f"[Demo] You asked: '{req.question}'. This is a mock response."
    return {"answer": answer}

# DICOM endpoint – returns dummy study list
@router.get("/dicom/patient/{patient_id}")
def get_dicom_studies(patient_id: int):
    dummy = [
        {"study_id": f"ST{patient_id}01", "description": "Chest CT", "date": "2024-09-01"},
        {"study_id": f"ST{patient_id}02", "description": "Mammography", "date": "2024-07-15"},
    ]
    return dummy

# Wearable data ingestion endpoint
class WearableData(BaseModel):
    timestamp: datetime
    heart_rate: int | None = None
    spo2: float | None = None
    steps: int | None = None

@router.post("/wearables/{patient_id}")
def ingest_wearable(patient_id: int, data: WearableData, db: Session = Depends(get_db)):
    # Stub – record could be saved to a WearableData model (not implemented).
    return {"status": "received", "patient_id": patient_id, "data": data.dict()}

# Digital Twin simulation endpoint
@router.get("/digital-twin/simulate/{patient_id}")
def simulate_digital_twin(patient_id: int):
    # Placeholder simulation results
    return {
        "patient_id": patient_id,
        "simulation": "basic",
        "projected_tumor_burden": [
            {"week": 0, "burden_pct": 100},
            {"week": 4, "burden_pct": 80},
            {"week": 12, "burden_pct": 45},
        ],
        "recommended_intervention": "Consider adding CDK4/6 inhibitor",
    }

# FHIR subscription creation (in‑memory stub)
class SubscriptionRequest(BaseModel):
    resource_type: str
    criteria: str
    endpoint: str

# Simple in‑memory store – would be persisted in real system
_subscriptions = []

@router.post("/fhir/subscriptions")
def create_subscription(req: SubscriptionRequest):
    sub = {
        "id": str(uuid.uuid4()),
        "resource_type": req.resource_type,
        "criteria": req.criteria,
        "endpoint": req.endpoint,
        "created": datetime.utcnow().isoformat(),
    }
    _subscriptions.append(sub)
    return sub

@router.get("/fhir/subscriptions")
def list_subscriptions():
    return _subscriptions

# End of file

# Duplicate subscription endpoints removed

# End of file

