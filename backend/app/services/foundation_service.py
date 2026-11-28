from sqlalchemy.orm import Session

from app.models.patient import (
    BiomarkerLabRecord,
    DiagnosisStaging,
    FollowUpEvent,
    ImagingRecord,
    PathologyRecord,
    Patient,
    ScreeningRecord,
    TreatmentRecord,
)
from app.schemas.foundation import (
    BiomarkerCreate,
    CohortSummaryResponse,
    DiagnosisCreate,
    FollowUpCreate,
    ImagingCreate,
    PathologyCreate,
    PatientCreate,
    PatientSummary,
    PatientTimelineResponse,
    ScreeningCreate,
    TimelineEvent,
    TreatmentCreate,
)


def list_patients(db: Session, cancer_type: str | None = None) -> list[PatientSummary]:
    query = db.query(Patient)
    if cancer_type:
        query = query.filter(Patient.cancer_type == cancer_type)
    patients = query.order_by(Patient.id.asc()).all()

    summaries: list[PatientSummary] = []
    for p in patients:
        latest_diag = p.diagnoses[-1] if p.diagnoses else None
        latest_path = p.pathology_records[-1] if p.pathology_records else None
        latest_fu = p.followups[-1] if p.followups else None
        summaries.append(
            PatientSummary(
                id=p.id,
                patient_code=p.patient_code,
                full_name=p.full_name,
                age=p.age,
                cancer_type=p.cancer_type,
                ethnicity=p.ethnicity,
                bmi=p.bmi,
                created_at=p.created_at,
                latest_stage=latest_diag.overall_stage if latest_diag else None,
                latest_subtype=(
                    (latest_diag.molecular_subtype if latest_diag and latest_diag.molecular_subtype else None)
                    or (latest_path.molecular_subtype if latest_path else None)
                ),
                latest_status=latest_fu.status if latest_fu else None,
            )
        )
    return summaries


def get_patient_or_none(db: Session, patient_id: int) -> Patient | None:
    return db.query(Patient).filter(Patient.id == patient_id).first()


def create_patient(db: Session, payload: PatientCreate) -> Patient:
    patient = Patient(**payload.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


def add_screening(db: Session, patient: Patient, payload: ScreeningCreate) -> ScreeningRecord:
    record = ScreeningRecord(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_biomarker(db: Session, patient: Patient, payload: BiomarkerCreate) -> BiomarkerLabRecord:
    record = BiomarkerLabRecord(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_imaging(db: Session, patient: Patient, payload: ImagingCreate) -> ImagingRecord:
    record = ImagingRecord(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_pathology(db: Session, patient: Patient, payload: PathologyCreate) -> PathologyRecord:
    record = PathologyRecord(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_diagnosis(db: Session, patient: Patient, payload: DiagnosisCreate) -> DiagnosisStaging:
    record = DiagnosisStaging(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_treatment(db: Session, patient: Patient, payload: TreatmentCreate) -> TreatmentRecord:
    record = TreatmentRecord(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def add_followup(db: Session, patient: Patient, payload: FollowUpCreate) -> FollowUpEvent:
    record = FollowUpEvent(patient_id=patient.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def build_patient_timeline(patient: Patient) -> PatientTimelineResponse:
    events: list[TimelineEvent] = []

    for s in patient.screenings:
        sev = "critical" if s.risk_flag == "high" else ("warning" if s.risk_flag == "intermediate" else "info")
        events.append(
            TimelineEvent(
                event_date=s.event_date,
                domain="Screening",
                title=f"{s.modality} ({s.risk_flag.upper()})",
                summary=s.result_summary,
                severity=sev,
                metadata={"hpv_genotype": s.hpv_genotype, "birads_score": s.birads_score},
            )
        )

    for b in patient.biomarkers:
        parts = []
        if b.er_status:
            parts.append(f"ER:{b.er_status}")
        if b.her2_status:
            parts.append(f"HER2:{b.her2_status}")
        if b.brca_status and b.brca_status != "WT":
            parts.append(f"{b.brca_status}+")
        if b.ca125_u_ml is not None:
            parts.append(f"CA-125:{b.ca125_u_ml}")
        if b.ctdna_vaf_pct is not None:
            parts.append(f"ctDNA:{b.ctdna_vaf_pct}%")
        sev = "warning" if (b.ctdna_vaf_pct and b.ctdna_vaf_pct >= 1.5) or (b.ca125_u_ml and b.ca125_u_ml >= 100) else "info"
        events.append(
            TimelineEvent(
                event_date=b.event_date,
                domain="Biomarker/Lab",
                title="Molecular & Lab Panel",
                summary=", ".join(parts) if parts else "Biomarker panel recorded",
                severity=sev,
                metadata={"ctdna_vaf_pct": b.ctdna_vaf_pct, "ca125_u_ml": b.ca125_u_ml},
            )
        )

    for img in patient.imaging_records:
        sev = "critical" if img.metastasis_sites else ("warning" if img.lymph_nodes_involved > 0 else "info")
        events.append(
            TimelineEvent(
                event_date=img.event_date,
                domain="Imaging",
                title=f"{img.modality} ({img.birads_or_orads or 'Diagnostic'})",
                summary=img.findings or f"Tumor {img.tumor_size_mm or 'N/A'} mm, LN+{img.lymph_nodes_involved}",
                severity=sev,
                metadata={"tumor_size_mm": img.tumor_size_mm, "metastasis_sites": img.metastasis_sites},
            )
        )

    for pat in patient.pathology_records:
        events.append(
            TimelineEvent(
                event_date=pat.event_date,
                domain="Pathology",
                title=f"{pat.histology} ({pat.grade})",
                summary=f"Subtype: {pat.molecular_subtype or 'Pending'}, Margins: {pat.margins_status}",
                severity="warning" if pat.lymphovascular_invasion else "info",
                metadata={"confirmed_by_biopsy": pat.confirmed_by_biopsy, "lvi": pat.lymphovascular_invasion},
            )
        )

    for d in patient.diagnoses:
        events.append(
            TimelineEvent(
                event_date=d.event_date,
                domain="Diagnosis/Staging",
                title=f"{d.primary_diagnosis} — {d.overall_stage}",
                summary=f"TNM: {d.tnm_t or '-'}/{d.tnm_n or '-'}/{d.tnm_m or '-'} | FIGO: {d.figo_stage or '-'}",
                severity="critical" if "IV" in d.overall_stage or "III" in d.overall_stage else "warning",
                metadata={"stage": d.overall_stage, "subtype": d.molecular_subtype},
            )
        )

    for tx in patient.treatments:
        sev = "critical" if tx.response == "PD" else "info"
        events.append(
            TimelineEvent(
                event_date=tx.start_date,
                domain="Treatment",
                title=f"[{tx.category.replace('_', ' ').title()}] {tx.regimen_name}",
                summary=f"Line {tx.line_of_therapy} | Response: {tx.response}",
                severity=sev,
                metadata={"category": tx.category, "response": tx.response},
            )
        )

    for fu in patient.followups:
        sev = "critical" if fu.status in ("Recurrence", "Progression") else ("warning" if fu.status == "Lost_to_FollowUp" else "info")
        events.append(
            TimelineEvent(
                event_date=fu.event_date,
                domain="Follow-up",
                title=f"Follow-up: {fu.status}",
                summary=fu.notes or f"ECOG PS {fu.ecog_ps}",
                severity=sev,
                metadata={"status": fu.status, "ecog_ps": fu.ecog_ps},
            )
        )

    events.sort(key=lambda e: e.event_date)
    return PatientTimelineResponse(
        patient_id=patient.id,
        patient_code=patient.patient_code,
        full_name=patient.full_name,
        cancer_type=patient.cancer_type,
        total_events=len(events),
        events=events,
    )


def get_cohort_summary(db: Session) -> CohortSummaryResponse:
    patients = db.query(Patient).all()
    by_type: dict[str, int] = {}
    by_stage: dict[str, int] = {}
    high_risk_screenings = 0
    active_treatments = 0

    for p in patients:
        by_type[p.cancer_type] = by_type.get(p.cancer_type, 0) + 1
        if p.diagnoses:
            stage = p.diagnoses[-1].overall_stage
            by_stage[stage] = by_stage.get(stage, 0) + 1
        else:
            by_stage["Unstaged/Screening"] = by_stage.get("Unstaged/Screening", 0) + 1
        high_risk_screenings += sum(1 for s in p.screenings if s.risk_flag == "high")
        active_treatments += sum(1 for t in p.treatments if t.response == "Ongoing")

    return CohortSummaryResponse(
        total_patients=len(patients),
        by_cancer_type=by_type,
        by_stage=by_stage,
        high_risk_screenings=high_risk_screenings,
        active_treatments=active_treatments,
    )


def import_patients_from_csv(db: Session, csv_text: str) -> dict:
    """Bulk-import anonymized oncology cohort rows from CSV into Tier 1 Foundation."""
    import csv
    import io
    from datetime import date

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    imported_ids: list[int] = []
    skipped = 0
    today = date.today()

    def _to_bool(val: str | None) -> bool:
        return str(val or "").strip().lower() in ("1", "true", "yes", "y")

    for row in reader:
        code = (row.get("patient_code") or "").strip()
        if not code or db.query(Patient).filter(Patient.patient_code == code).first():
            skipped += 1
            continue

        ctype = (row.get("cancer_type") or "breast").strip().lower()
        if ctype not in ("breast", "cervical", "ovarian", "endometrial"):
            ctype = "breast"

        patient = Patient(
            patient_code=code,
            full_name=(row.get("full_name") or code).strip(),
            age=int(row.get("age") or 50),
            cancer_type=ctype,
            ethnicity=(row.get("ethnicity") or "Asian").strip(),
            bmi=float(row.get("bmi") or 22.5),
        )
        db.add(patient)
        db.flush()

        stage = (row.get("stage") or "").strip()
        subtype = (row.get("molecular_subtype") or "").strip() or None
        if stage:
            db.add(
                DiagnosisStaging(
                    patient_id=patient.id,
                    event_date=today,
                    primary_diagnosis=f"{ctype.title()} Carcinoma",
                    overall_stage=stage,
                    molecular_subtype=subtype,
                )
            )

        ctdna_raw = (row.get("ctdna_vaf_pct") or "").strip()
        if any(row.get(k) for k in ("er_status", "her2_status", "brca_status", "ctdna_vaf_pct", "pik3ca_mut", "esr1_mut")):
            db.add(
                BiomarkerLabRecord(
                    patient_id=patient.id,
                    event_date=today,
                    er_status=(row.get("er_status") or "").strip() or None,
                    her2_status=(row.get("her2_status") or "").strip() or None,
                    brca_status=(row.get("brca_status") or "").strip() or None,
                    pik3ca_mut=_to_bool(row.get("pik3ca_mut")),
                    esr1_mut=_to_bool(row.get("esr1_mut")),
                    ctdna_vaf_pct=float(ctdna_raw) if ctdna_raw else None,
                )
            )

        regimen = (row.get("treatment_regimen") or "").strip()
        if regimen:
            db.add(
                TreatmentRecord(
                    patient_id=patient.id,
                    start_date=today,
                    category="targeted_therapy",
                    regimen_name=regimen,
                    response=(row.get("treatment_response") or "Ongoing").strip(),
                )
            )

        imported_ids.append(patient.id)

    db.commit()
    return {
        "imported_count": len(imported_ids),
        "skipped_count": skipped,
        "patient_ids": imported_ids,
    }
