from datetime import date
from sqlalchemy.orm import Session

from app.models.patient import BiomarkerLabRecord, DiagnosisStaging, Patient, TreatmentRecord


def export_patient_fhir_bundle(patient: Patient) -> dict:
    """Export a WomenOnco AI patient record as an HL7 FHIR R4 Bundle."""
    entries: list[dict] = [
        {
            "resource": {
                "resourceType": "Patient",
                "id": str(patient.id),
                "identifier": [{"system": "urn:womenonco:patient-code", "value": patient.patient_code}],
                "name": [{"text": patient.full_name}],
                "gender": "female",
                "extension": [
                    {"url": "urn:womenonco:age", "valueInteger": patient.age},
                    {"url": "urn:womenonco:cancer-type", "valueString": patient.cancer_type},
                ],
            }
        }
    ]

    for d in patient.diagnoses:
        entries.append(
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": f"cond-{d.id}",
                    "subject": {"reference": f"Patient/{patient.id}"},
                    "code": {"text": d.primary_diagnosis},
                    "stage": [{"summary": {"text": d.overall_stage}}],
                    "recordedDate": d.event_date.isoformat(),
                }
            }
        )

    for b in patient.biomarkers:
        obs_components = []
        if b.er_status:
            obs_components.append({"code": {"text": "ER"}, "valueString": b.er_status})
        if b.her2_status:
            obs_components.append({"code": {"text": "HER2"}, "valueString": b.her2_status})
        if b.brca_status:
            obs_components.append({"code": {"text": "BRCA"}, "valueString": b.brca_status})
        if b.ctdna_vaf_pct is not None:
            obs_components.append({"code": {"text": "ctDNA VAF %"}, "valueQuantity": {"value": b.ctdna_vaf_pct, "unit": "%"}})
        if b.ca125_u_ml is not None:
            obs_components.append({"code": {"text": "CA-125"}, "valueQuantity": {"value": b.ca125_u_ml, "unit": "U/mL"}})

        entries.append(
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": f"obs-bio-{b.id}",
                    "status": "final",
                    "code": {"text": "Oncology Biomarker Panel"},
                    "subject": {"reference": f"Patient/{patient.id}"},
                    "effectiveDateTime": b.event_date.isoformat(),
                    "component": obs_components,
                }
            }
        )

    for tx in patient.treatments:
        entries.append(
            {
                "resource": {
                    "resourceType": "MedicationStatement",
                    "id": f"tx-{tx.id}",
                    "status": "active" if tx.response == "Ongoing" else "completed",
                    "subject": {"reference": f"Patient/{patient.id}"},
                    "medicationCodeableConcept": {"text": f"[{tx.category}] {tx.regimen_name}"},
                    "effectivePeriod": {
                        "start": tx.start_date.isoformat(),
                        **({"end": tx.end_date.isoformat()} if tx.end_date else {}),
                    },
                    "note": [{"text": f"Response: {tx.response}"}],
                }
            }
        )

    return {
        "resourceType": "Bundle",
        "type": "collection",
        "total": len(entries),
        "entry": entries,
    }


def import_patient_fhir_bundle(db: Session, bundle: dict) -> Patient:
    """Import an HL7 FHIR R4 Bundle into WomenOnco AI."""
    entries = bundle.get("entry", [])
    pat_res = next((e.get("resource", {}) for e in entries if e.get("resource", {}).get("resourceType") == "Patient"), None)
    if not pat_res:
        raise ValueError("FHIR Bundle must contain a Patient resource")

    code = (pat_res.get("identifier") or [{}])[0].get("value") or f"FHIR-{date.today().isoformat()}"
    name = (pat_res.get("name") or [{}])[0].get("text") or "FHIR Imported Patient"
    age = 45
    cancer_type = "breast"
    for ext in pat_res.get("extension", []):
        if ext.get("url") == "urn:womenonco:age":
            age = int(ext.get("valueInteger", 45))
        elif ext.get("url") == "urn:womenonco:cancer-type":
            ct = ext.get("valueString", "breast").lower()
            if ct in ("breast", "cervical", "ovarian", "endometrial"):
                cancer_type = ct

    patient = Patient(
        patient_code=code,
        full_name=name,
        age=age,
        cancer_type=cancer_type,
    )
    db.add(patient)
    db.flush()

    for e in entries:
        res = e.get("resource", {})
        rtype = res.get("resourceType")
        if rtype == "Condition":
            diag_text = (res.get("code") or {}).get("text") or f"{cancer_type.title()} Carcinoma"
            stage_text = ((res.get("stage") or [{}])[0].get("summary") or {}).get("text") or "Stage II"
            rec_date = date.fromisoformat(res.get("recordedDate", date.today().isoformat()))
            db.add(
                DiagnosisStaging(
                    patient_id=patient.id,
                    event_date=rec_date,
                    primary_diagnosis=diag_text,
                    overall_stage=stage_text,
                )
            )
        elif rtype == "Observation":
            eff = date.fromisoformat(res.get("effectiveDateTime", date.today().isoformat())[:10])
            bio_kwargs: dict = {"patient_id": patient.id, "event_date": eff}
            for comp in res.get("component", []):
                cname = (comp.get("code") or {}).get("text", "").upper()
                if cname == "ER":
                    bio_kwargs["er_status"] = comp.get("valueString")
                elif cname == "HER2":
                    bio_kwargs["her2_status"] = comp.get("valueString")
                elif cname == "BRCA":
                    bio_kwargs["brca_status"] = comp.get("valueString")
                elif "CTDNA" in cname:
                    bio_kwargs["ctdna_vaf_pct"] = (comp.get("valueQuantity") or {}).get("value")
                elif "CA-125" in cname:
                    bio_kwargs["ca125_u_ml"] = (comp.get("valueQuantity") or {}).get("value")
            db.add(BiomarkerLabRecord(**bio_kwargs))
        elif rtype == "MedicationStatement":
            med_text = (res.get("medicationCodeableConcept") or {}).get("text") or "Systemic Therapy"
            start_str = (res.get("effectivePeriod") or {}).get("start", date.today().isoformat())
            db.add(
                TreatmentRecord(
                    patient_id=patient.id,
                    start_date=date.fromisoformat(start_str[:10]),
                    category="targeted_therapy",
                    regimen_name=med_text,
                    response="Ongoing",
                )
            )

    db.commit()
    db.refresh(patient)
    return patient
