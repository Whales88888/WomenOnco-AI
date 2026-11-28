from datetime import UTC, datetime
from html import escape

from app.models.patient import Patient
from app.services import (
    clinical_ai_service,
    evolution_service,
    patient_companion_service,
    precision_service,
    trial_matcher_service,
)


def generate_tumor_board_report(patient: Patient) -> dict:
    """Generate a structured Multidisciplinary Tumor Board (MDT) & Patient Clinical Report."""
    dx = clinical_ai_service.run_diagnosis_support(patient)
    st = clinical_ai_service.run_staging_support(patient)
    tx = clinical_ai_service.run_treatment_management(patient)
    prec = precision_service.build_precision_profile(patient)
    res = evolution_service.predict_treatment_resistance(patient)
    rec = evolution_service.predict_recurrence_risk(patient)
    trials = trial_matcher_service.match_clinical_trials(patient)
    comp = patient_companion_service.build_patient_companion_guide(patient)

    top_drugs = prec.drug_predictions[:3]
    top_trials = trials["trials"][:2]

    return {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "patient_code": patient.patient_code,
        "full_name": patient.full_name,
        "age": patient.age,
        "cancer_type": patient.cancer_type,
        "diagnosis": dx.suspected_diagnosis,
        "molecular_subtype": dx.molecular_subtype_impression,
        "stage": st.overall_stage,
        "biopsy_confirmed": dx.biopsy_confirmed,
        "top_precision_regimens": [
            {"regimen": d.regimen_name, "predicted_response_pct": d.predicted_response_pct, "tier": d.match_tier}
            for d in top_drugs
        ],
        "resistance_risk": {
            "tier": res.resistance_risk_tier,
            "probability_pct": round(res.resistance_probability * 100, 1),
            "mechanisms": res.suspected_mechanisms,
        },
        "recurrence_5yr_pct": rec.horizons[-1].estimated_recurrence_risk_pct if rec.horizons else None,
        "who_60_day_cascade": comp["who_60_day_cascade"],
        "matched_clinical_trials": top_trials,
        "guideline_options": [
            {"modality": o.modality, "regimen": o.regimen, "priority": o.priority}
            for o in tx.recommended_options
        ],
        "disclaimer": dx.disclaimer,
    }


def render_tumor_board_html(report: dict) -> str:
    """Render a clean printable HTML sheet for hospital Tumor Board meetings."""
    drugs_html = "".join(
        f"<li><strong>{escape(d['regimen'])}</strong> — {d['predicted_response_pct']}% ({escape(d['tier'])})</li>"
        for d in report["top_precision_regimens"]
    )
    trials_html = "".join(
        f"<li><strong>{escape(t['trial_id'])}</strong>: {escape(t['title'])} ({escape(t['eligibility_status'])})</li>"
        for t in report["matched_clinical_trials"]
    ) or "<li>No matched clinical trials</li>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>MDT Report — {escape(report['patient_code'])}</title>
  <style>
    body {{ font-family: Arial, sans-serif; max-width: 820px; margin: 24px auto; color: #111; line-height: 1.45; }}
    h1 {{ border-bottom: 2px solid #be185d; padding-bottom: 6px; font-size: 20px; }}
    h2 {{ font-size: 15px; color: #0369a1; margin-top: 18px; }}
    .box {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px 14px; margin-top: 8px; background: #f8fafc; }}
    .disc {{ font-size: 12px; color: #475569; margin-top: 20px; font-style: italic; }}
    @media print {{ button {{ display: none; }} }}
  </style>
</head>
<body>
  <button onclick="window.print()" style="float:right;padding:6px 12px;">Print / Save PDF</button>
  <h1>WomenOnco AI — Multidisciplinary Tumor Board (MDT) Summary</h1>
  <div class="box">
    <strong>Patient:</strong> {escape(report['full_name'])} ({escape(report['patient_code'])}) · Age {report['age']} · <strong>Cancer:</strong> {escape(report['cancer_type'].upper())}<br/>
    <strong>Diagnosis:</strong> {escape(report['diagnosis'])} · <strong>Stage:</strong> {escape(report['stage'])} · <strong>Subtype:</strong> {escape(report['molecular_subtype'])}<br/>
    <strong>Biopsy Confirmed:</strong> {'Yes' if report['biopsy_confirmed'] else 'No (Pending)'} · <strong>Generated:</strong> {escape(report['generated_at_utc'][:19])} UTC
  </div>
  <h2>1. Precision Oncology Top Regimens</h2>
  <ul>{drugs_html}</ul>
  <h2>2. Resistance &amp; Recurrence Risk</h2>
  <div class="box">
    <strong>Resistance Risk:</strong> {escape(report['resistance_risk']['tier'])} ({report['resistance_risk']['probability_pct']}%)<br/>
    <strong>5-Year Estimated Recurrence Risk:</strong> {report['recurrence_5yr_pct']}%
  </div>
  <h2>3. Matched 2026–2027 Clinical Trials</h2>
  <ul>{trials_html}</ul>
  <p class="disc">{escape(report['disclaimer'])}</p>
</body>
</html>"""
