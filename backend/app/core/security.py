import base64
import hashlib
import hmac
import json
import os
import time
from fastapi import Header, HTTPException
from sqlalchemy.orm import Session

from app.models.audit import AuditLog


SECRET_KEY = os.environ.get("WOMENONCO_SECRET_KEY", "womenonco-clinical-dev-secret-change-in-prod").encode()

DEMO_USERS = {
    "doctor": {"username": "dr.linh", "role": "doctor", "display_name": "BS. Nguyễn Linh (Oncologist)"},
    "researcher": {"username": "res.minh", "role": "researcher", "display_name": "TS. Minh (Cancer Researcher)"},
    "patient": {"username": "patient.portal", "role": "patient", "display_name": "Patient Portal"},
}


def issue_token(username: str, role: str, ttl_seconds: int = 86400) -> str:
    payload = {"sub": username, "role": role, "exp": int(time.time()) + ttl_seconds}
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    sig = hmac.new(SECRET_KEY, raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_token(token: str) -> dict:
    try:
        raw, sig = token.split(".", 1)
        expected = hmac.new(SECRET_KEY, raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError("Invalid signature")
        payload = json.loads(base64.urlsafe_b64decode(raw.encode()).decode())
        if payload.get("exp", 0) < time.time():
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired clinical access token") from exc


def get_actor_context(
    authorization: str | None = Header(default=None),
    x_clinical_role: str | None = Header(default=None),
) -> dict:
    """Resolve authenticated actor; defaults to demo clinician when no header is provided."""
    if authorization and authorization.startswith("Bearer "):
        return verify_token(authorization.removeprefix("Bearer ").strip())
    role = x_clinical_role if x_clinical_role in DEMO_USERS else "doctor"
    user = DEMO_USERS[role]
    return {"sub": user["username"], "role": user["role"]}


def require_roles(*allowed_roles: str):
    def _checker(authorization: str | None = Header(default=None), x_clinical_role: str | None = Header(default=None)) -> dict:
        actor = get_actor_context(authorization=authorization, x_clinical_role=x_clinical_role)
        if actor["role"] not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{actor['role']}' is not authorized. Required: {', '.join(allowed_roles)}",
            )
        return actor

    return _checker


def record_audit_event(
    db: Session,
    actor: dict,
    action: str,
    resource_type: str,
    resource_id: str | int = "",
    details: str = "",
) -> None:
    entry = AuditLog(
        actor_username=actor.get("sub", "unknown"),
        actor_role=actor.get("role", "unknown"),
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details=details,
    )
    db.add(entry)
    db.commit()
