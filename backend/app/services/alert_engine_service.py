from datetime import date
from sqlalchemy.orm import Session

from app.models.patient import Patient


def scan_cohort_clinical_alerts(db: Session) -> dict:
    """Real-time hospital safety net: scan all patients for molecular progression, WHO <60d gaps, and missing workup."""
    patients = db.query(Patient).all()
    alerts: list[dict] = []

    for p in patients:
        # 1. Molecular progression / ctDNA rebound alert
        if len(p.biomarkers) >= 2:
            first_ct = p.biomarkers[0].ctdna_vaf_pct
            last_ct = p.biomarkers[-1].ctdna_vaf_pct
            if first_ct is not None and last_ct is not None and last_ct >= first_ct * 1.5 and last_ct >= 1.5:
                alerts.append({
                    "severity": "Critical",
                    "patient_id": p.id,
                    "patient_code": p.patient_code,
                    "full_name": p.full_name,
                    "cancer_type": p.cancer_type,
                    "category": "Molecular Progression (ctDNA)",
                    "message": f"ctDNA VAF surged from {first_ct}% to {last_ct}% — evaluate early therapy switch before scan progression.",
                })

        # 2. Acquired ESR1 resistance mutation alert
        latest_bio = p.biomarkers[-1] if p.biomarkers else None
        if latest_bio and latest_bio.esr1_mut:
            alerts.append({
                "severity": "High",
                "patient_id": p.id,
                "patient_code": p.patient_code,
                "full_name": p.full_name,
                "cancer_type": p.cancer_type,
                "category": "Acquired Resistance Mutation",
                "message": "ESR1 mutation detected — Aromatase Inhibitor likely losing efficacy; review Oral SERD transition.",
            })

        # 3. WHO <60-day screening-to-treatment gap alert
        if p.screenings:
            high_scr = [s for s in p.screenings if s.risk_flag == "high"]
            if high_scr and not p.treatments:
                days_waiting = (date.today() - high_scr[0].event_date).days
                alerts.append({
                    "severity": "Critical" if days_waiting > 60 else "High",
                    "patient_id": p.id,
                    "patient_code": p.patient_code,
                    "full_name": p.full_name,
                    "cancer_type": p.cancer_type,
                    "category": "WHO <60-Day Cascade Gap",
                    "message": f"High-risk screen ({high_scr[0].modality}) has no recorded treatment after {days_waiting} days.",
                })

        # 4. Missing essential precision biomarker panel
        if not latest_bio:
            alerts.append({
                "severity": "Moderate",
                "patient_id": p.id,
                "patient_code": p.patient_code,
                "full_name": p.full_name,
                "cancer_type": p.cancer_type,
                "category": "Incomplete Molecular Workup",
                "message": "No biomarker/genomic panel recorded; precision therapy matching is blocked.",
            })

    rank = {"Critical": 0, "High": 1, "Moderate": 2}
    alerts.sort(key=lambda a: rank.get(a["severity"], 3))
    return {
        "total_patients_scanned": len(patients),
        "total_alerts": len(alerts),
        "critical_count": sum(1 for a in alerts if a["severity"] == "Critical"),
        "alerts": alerts,
    }
