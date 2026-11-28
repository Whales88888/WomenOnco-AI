# WomenOnco-AI
Integrated AI platform for women's cancer intelligence, clinical decision support, longitudinal monitoring, and cancer research across **Breast, Cervical, Ovarian, and Endometrial** cancers.

## 5-Tier Architecture

1. **Tier 1 — Cancer Foundation** (`/api/v1/foundation/*`):
   - SQLite + SQLAlchemy EHR & oncology data model (`Patient`, `ScreeningRecord`, `BiomarkerLabRecord`, `ImagingRecord`, `PathologyRecord`, `DiagnosisStaging`, `TreatmentRecord`, `FollowUpEvent`).
   - Unified chronological `PatientTimeline` and WHO/NCCN-aligned `CancerKnowledgeBase`.
   - Pre-seeded with 8 longitudinal synthetic patients across all 4 women's cancers.
2. **Tier 2 — Clinical AI** (`/api/v1/clinical-ai/*`):
   - Early Detection & Screening Triage (including WHO HPV16/18 genotyping & follow-up gap detection).
   - Multi-modal Diagnosis Support (with mandatory biopsy/pathology confirmation disclaimer).
   - Automated TNM / FIGO 2018 / FIGO 2023 Staging Support & Subtype Treatment Management.
3. **Tier 3 — Precision Oncology** (`/api/v1/precision/*`):
   - Personalized Patient Cancer Profile & Multi-Regimen Drug Response Prediction (`0–100%`).
4. **Tier 4 — Cancer Evolution & Failure** (`/api/v1/evolution/*`):
   - Treatment Resistance Predictor, Site-Specific Metastasis Risk, Longitudinal Recurrence Risk (1/3/5-year), and Clonal Tumor Evolution Model.
5. **Tier 5 — Frontier Cancer Research** (`/api/v1/frontier/*`):
   - Patient-specific Digital Tumor Twin & 24-week Treatment Simulation sandbox.
   - Cohort AI Hypothesis Generator for research discovery.

## Quick Start

```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8000
```

- **Interactive 5-Tier Dashboard**: `http://127.0.0.1:8000/`
- **OpenAPI / Swagger Docs**: `http://127.0.0.1:8000/docs`
- **Run Tests**:
```bash
cd backend
.venv/bin/pytest -v tests/test_platform.py
```
