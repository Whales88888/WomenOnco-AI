from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Patient(Base):
    """Core patient record integrating demographics, history, and longitudinal oncology events."""

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    age: Mapped[int] = mapped_column(Integer)
    cancer_type: Mapped[str] = mapped_column(String(32), index=True)  # breast, cervical, ovarian, endometrial
    ethnicity: Mapped[str] = mapped_column(String(64), default="Asian")
    bmi: Mapped[float] = mapped_column(Float, default=22.5)

    medical_history: Mapped[dict] = mapped_column(JSON, default=dict)
    family_history: Mapped[dict] = mapped_column(JSON, default=dict)
    symptoms: Mapped[list] = mapped_column(JSON, default=list)
    lifestyle: Mapped[dict] = mapped_column(JSON, default=dict)
    menstrual_reproductive_history: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    screenings: Mapped[list["ScreeningRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="ScreeningRecord.event_date"
    )
    biomarkers: Mapped[list["BiomarkerLabRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="BiomarkerLabRecord.event_date"
    )
    imaging_records: Mapped[list["ImagingRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="ImagingRecord.event_date"
    )
    pathology_records: Mapped[list["PathologyRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="PathologyRecord.event_date"
    )
    diagnoses: Mapped[list["DiagnosisStaging"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="DiagnosisStaging.event_date"
    )
    treatments: Mapped[list["TreatmentRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="TreatmentRecord.start_date"
    )
    followups: Mapped[list["FollowUpEvent"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", order_by="FollowUpEvent.event_date"
    )


class ScreeningRecord(Base):
    __tablename__ = "screening_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)
    modality: Mapped[str] = mapped_column(String(64))
    result_summary: Mapped[str] = mapped_column(String(255))
    hpv_genotype: Mapped[str | None] = mapped_column(String(32), nullable=True)
    birads_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_flag: Mapped[str] = mapped_column(String(32), default="normal")  # normal, intermediate, high

    patient: Mapped["Patient"] = relationship(back_populates="screenings")


class BiomarkerLabRecord(Base):
    __tablename__ = "biomarker_lab_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)

    # Immunohistochemistry & receptor status
    er_status: Mapped[str | None] = mapped_column(String(16), nullable=True)  # Positive / Negative
    pr_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    her2_status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # 0, 1+, 2+/ISH-, 3+/Positive
    ki67_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Genomics & molecular markers
    brca_status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # WT, BRCA1, BRCA2
    pik3ca_mut: Mapped[bool] = mapped_column(Boolean, default=False)
    tp53_mut: Mapped[bool] = mapped_column(Boolean, default=False)
    esr1_mut: Mapped[bool] = mapped_column(Boolean, default=False)
    mmr_msi_status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # pMMR/MSS, dMMR/MSI-H
    pole_mut: Mapped[bool] = mapped_column(Boolean, default=False)
    pdl1_cps: Mapped[float | None] = mapped_column(Float, nullable=True)
    hrd_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Serum & liquid biopsy longitudinal biomarkers
    ca125_u_ml: Mapped[float | None] = mapped_column(Float, nullable=True)
    he4_pmol_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    ctdna_vaf_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    patient: Mapped["Patient"] = relationship(back_populates="biomarkers")


class ImagingRecord(Base):
    __tablename__ = "imaging_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)
    modality: Mapped[str] = mapped_column(String(64))
    tumor_size_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    lymph_nodes_involved: Mapped[int] = mapped_column(Integer, default=0)
    metastasis_sites: Mapped[list] = mapped_column(JSON, default=list)
    birads_or_orads: Mapped[str | None] = mapped_column(String(32), nullable=True)
    endometrial_thickness_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    findings: Mapped[str] = mapped_column(Text, default="")

    patient: Mapped["Patient"] = relationship(back_populates="imaging_records")


class PathologyRecord(Base):
    __tablename__ = "pathology_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)
    histology: Mapped[str] = mapped_column(String(128))
    grade: Mapped[str] = mapped_column(String(16), default="G2")
    margins_status: Mapped[str] = mapped_column(String(32), default="Negative")
    lymphovascular_invasion: Mapped[bool] = mapped_column(Boolean, default=False)
    molecular_subtype: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confirmed_by_biopsy: Mapped[bool] = mapped_column(Boolean, default=True)

    patient: Mapped["Patient"] = relationship(back_populates="pathology_records")


class DiagnosisStaging(Base):
    __tablename__ = "diagnosis_stagings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)
    primary_diagnosis: Mapped[str] = mapped_column(String(128))
    tnm_t: Mapped[str | None] = mapped_column(String(16), nullable=True)
    tnm_n: Mapped[str | None] = mapped_column(String(16), nullable=True)
    tnm_m: Mapped[str | None] = mapped_column(String(16), nullable=True)
    figo_stage: Mapped[str | None] = mapped_column(String(16), nullable=True)
    overall_stage: Mapped[str] = mapped_column(String(32))
    molecular_subtype: Mapped[str | None] = mapped_column(String(64), nullable=True)

    patient: Mapped["Patient"] = relationship(back_populates="diagnoses")


class TreatmentRecord(Base):
    __tablename__ = "treatment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    category: Mapped[str] = mapped_column(String(32))
    regimen_name: Mapped[str] = mapped_column(String(128))
    line_of_therapy: Mapped[int] = mapped_column(Integer, default=1)
    response: Mapped[str] = mapped_column(String(32), default="Ongoing")
    adverse_events: Mapped[str] = mapped_column(Text, default="")

    patient: Mapped["Patient"] = relationship(back_populates="treatments")


class FollowUpEvent(Base):
    __tablename__ = "followup_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    event_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(64))
    ecog_ps: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str] = mapped_column(Text, default="")

    patient: Mapped["Patient"] = relationship(back_populates="followups")
