import math
from sqlalchemy.orm import Session

from app.models.patient import Patient


FEATURE_NAMES = [
    "age_norm",
    "stage_severity",
    "tumor_size_norm",
    "lymph_nodes_norm",
    "has_metastasis",
    "ctdna_vaf_norm",
    "esr1_mut",
    "tp53_mut",
    "lvi_present",
]

# Calibrated baseline weights (updated dynamically when trained on cohort)
_MODEL_STATE = {
    "weights": [0.25, 1.15, 0.45, 0.55, 1.35, 0.95, 1.25, 0.65, 0.45],
    "bias": -2.1,
    "trained_samples": 0,
    "cohort_brier_score": None,
}


def _sigmoid(z: float) -> float:
    z = max(-20.0, min(20.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def extract_feature_vector(patient: Patient) -> list[float]:
    bio = patient.biomarkers[-1] if patient.biomarkers else None
    img = patient.imaging_records[-1] if patient.imaging_records else None
    pat = patient.pathology_records[-1] if patient.pathology_records else None
    diag = patient.diagnoses[-1] if patient.diagnoses else None

    stage_str = diag.overall_stage if diag else ""
    stage_sev = 0.25
    if "IV" in stage_str:
        stage_sev = 1.0
    elif "III" in stage_str:
        stage_sev = 0.75
    elif "II" in stage_str:
        stage_sev = 0.5

    return [
        min(1.0, patient.age / 100.0),
        stage_sev,
        min(1.0, (img.tumor_size_mm or 20.0) / 100.0) if img else 0.2,
        min(1.0, (img.lymph_nodes_involved or 0) / 5.0) if img else 0.0,
        1.0 if (img and img.metastasis_sites) else 0.0,
        min(1.0, (bio.ctdna_vaf_pct or 0.0) / 5.0) if bio else 0.0,
        1.0 if (bio and bio.esr1_mut) else 0.0,
        1.0 if (bio and bio.tp53_mut) else 0.0,
        1.0 if (pat and pat.lymphovascular_invasion) else 0.0,
    ]


def train_cohort_risk_model(db: Session, epochs: int = 120, lr: float = 0.25) -> dict:
    """Train L2-regularized logistic progression risk model on current SQLite cohort."""
    patients = db.query(Patient).all()
    if len(patients) < 2:
        return {"status": "skipped", "reason": "Need at least 2 patients to train"}

    x_list = [extract_feature_vector(p) for p in patients]
    y_list = [
        1.0
        if (any(t.response == "PD" for t in p.treatments) or any(f.status in ("Progression", "Recurrence") for f in p.followups))
        else 0.0
        for p in patients
    ]

    weights = list(_MODEL_STATE["weights"])
    bias = float(_MODEL_STATE["bias"])
    n = len(patients)
    l2 = 0.02

    for _ in range(epochs):
        grad_w = [0.0] * len(weights)
        grad_b = 0.0
        for x, y in zip(x_list, y_list):
            pred = _sigmoid(sum(w * xi for w, xi in zip(weights, x)) + bias)
            err = pred - y
            for j in range(len(weights)):
                grad_w[j] += err * x[j]
            grad_b += err
        for j in range(len(weights)):
            weights[j] -= lr * ((grad_w[j] / n) + l2 * weights[j])
        bias -= lr * (grad_b / n)

    brier = sum((_sigmoid(sum(w * xi for w, xi in zip(weights, x)) + bias) - y) ** 2 for x, y in zip(x_list, y_list)) / n
    _MODEL_STATE["weights"] = [round(w, 4) for w in weights]
    _MODEL_STATE["bias"] = round(bias, 4)
    _MODEL_STATE["trained_samples"] = n
    _MODEL_STATE["cohort_brier_score"] = round(brier, 4)

    return {
        "status": "trained",
        "trained_samples": n,
        "epochs": epochs,
        "cohort_brier_score": _MODEL_STATE["cohort_brier_score"],
        "feature_weights": dict(zip(FEATURE_NAMES, _MODEL_STATE["weights"])),
    }


def predict_ml_progression_risk(patient: Patient) -> dict:
    x = extract_feature_vector(patient)
    weights = _MODEL_STATE["weights"]
    bias = float(_MODEL_STATE["bias"])
    z = sum(w * xi for w, xi in zip(weights, x)) + bias
    prob = round(_sigmoid(z), 3)

    contributions = sorted(
        [
            {"feature": name, "value": round(val, 2), "contribution": round(w * val, 3)}
            for name, val, w in zip(FEATURE_NAMES, x, weights)
            if val > 0
        ],
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    return {
        "patient_id": patient.id,
        "ml_progression_probability": prob,
        "model_trained_samples": _MODEL_STATE["trained_samples"],
        "cohort_brier_score": _MODEL_STATE["cohort_brier_score"],
        "top_feature_contributions": contributions[:5],
    }
