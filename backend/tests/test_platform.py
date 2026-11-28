from datetime import date
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_dashboard(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert len(body["tiers"]) == 5

    dash = client.get("/")
    assert dash.status_code == 200
    assert "WomenOnco AI" in dash.text


def test_tier1_foundation_and_knowledge_base(client: TestClient):
    summary = client.get("/api/v1/foundation/cohort/summary")
    assert summary.status_code == 200
    assert summary.json()["total_patients"] >= 8

    kb = client.get("/api/v1/foundation/knowledge-base")
    assert kb.status_code == 200
    assert len(kb.json()) == 4

    patients = client.get("/api/v1/foundation/patients?cancer_type=breast").json()
    assert len(patients) >= 2
    first_id = patients[0]["id"]

    timeline = client.get(f"/api/v1/foundation/patients/{first_id}/timeline")
    assert timeline.status_code == 200
    tl_data = timeline.json()
    assert tl_data["total_events"] >= 4
    dates = [ev["event_date"] for ev in tl_data["events"]]
    assert dates == sorted(dates)


def test_tier1_create_patient_and_records(client: TestClient):
    import uuid

    payload = {
        "patient_code": f"WO-TEST-{uuid.uuid4().hex[:6]}",
        "full_name": "Test Patient",
        "age": 45,
        "cancer_type": "cervical",
        "symptoms": ["Abnormal bleeding"],
    }
    created = client.post("/api/v1/foundation/patients", json=payload)
    if created.status_code == 201:
        pid = created.json()["id"]
        scr = client.post(
            f"/api/v1/foundation/patients/{pid}/screenings",
            json={
                "event_date": "2025-03-01",
                "modality": "HPV_Testing",
                "result_summary": "HPV16 positive",
                "hpv_genotype": "HPV16",
                "risk_flag": "high",
            },
        )
        assert scr.status_code == 201
        ed = client.get(f"/api/v1/clinical-ai/patients/{pid}/early-detection")
        assert ed.status_code == 200
        assert ed.json()["screening_gap_detected"] is True


def test_tier2_clinical_ai(client: TestClient):
    patients = client.get("/api/v1/foundation/patients").json()
    pid = patients[0]["id"]

    ed = client.get(f"/api/v1/clinical-ai/patients/{pid}/early-detection")
    assert ed.status_code == 200
    assert 0.0 <= ed.json()["risk_score"] <= 1.0

    dx = client.get(f"/api/v1/clinical-ai/patients/{pid}/diagnosis-support")
    assert dx.status_code == 200
    assert "biopsy" in dx.json()["disclaimer"].lower()

    st = client.get(f"/api/v1/clinical-ai/patients/{pid}/staging-support")
    assert st.status_code == 200
    assert st.json()["overall_stage"]

    tx = client.get(f"/api/v1/clinical-ai/patients/{pid}/treatment-management")
    assert tx.status_code == 200
    assert len(tx.json()["recommended_options"]) >= 1


def test_tier3_precision_oncology(client: TestClient):
    ov_patients = client.get("/api/v1/foundation/patients?cancer_type=ovarian").json()
    brca_ov_id = ov_patients[0]["id"]  # WO-OV-001 BRCA2+

    prof = client.get(f"/api/v1/precision/patients/{brca_ov_id}/profile")
    assert prof.status_code == 200
    data = prof.json()
    assert data["hrd_vulnerability_score"] >= 0.7
    parp = next(d for d in data["drug_predictions"] if "PARP" in d["regimen_name"])
    assert parp["predicted_response_pct"] >= 75.0


def test_tier4_cancer_evolution(client: TestClient):
    br_patients = client.get("/api/v1/foundation/patients?cancer_type=breast").json()
    esr1_br_id = br_patients[0]["id"]  # WO-BR-001 ESR1+ rising ctDNA

    res = client.get(f"/api/v1/evolution/patients/{esr1_br_id}/resistance")
    assert res.status_code == 200
    assert res.json()["resistance_probability"] >= 0.5

    met = client.get(f"/api/v1/evolution/patients/{esr1_br_id}/metastasis")
    assert met.status_code == 200
    assert len(met.json()["organ_risks"]) >= 3

    rec = client.get(f"/api/v1/evolution/patients/{esr1_br_id}/recurrence")
    assert rec.status_code == 200
    assert len(rec.json()["horizons"]) == 3

    evo = client.get(f"/api/v1/evolution/patients/{esr1_br_id}/tumor-evolution")
    assert evo.status_code == 200
    assert len(evo.json()["evolution_trajectory"]) == 3


def test_tier5_frontier_research(client: TestClient):
    patients = client.get("/api/v1/foundation/patients").json()
    pid = patients[0]["id"]

    twin = client.get(f"/api/v1/frontier/patients/{pid}/digital-twin")
    assert twin.status_code == 200
    assert twin.json()["tumor_burden_cells_log10"] > 0

    sim = client.post(f"/api/v1/frontier/patients/{pid}/simulate", json={"weeks": 24})
    assert sim.status_code == 200
    assert len(sim.json()["scenarios"]) >= 4

    hyp = client.get("/api/v1/frontier/hypotheses")
    assert hyp.status_code == 200
    assert hyp.json()["hypotheses_generated"] >= 2

    inv = client.get(f"/api/v1/frontier/patients/{pid}/future-inventions")
    assert inv.status_code == 200
    assert len(inv.json()["inventions"]) == 5


def test_clinical_ops_companion_fhir_and_ml(client: TestClient):
    import uuid

    # 1. RBAC token & enforcement
    tok = client.post("/api/v1/auth/token", json={"role": "patient"}).json()["access_token"]
    denied = client.get("/api/v1/audit/logs", headers={"Authorization": f"Bearer {tok}"})
    assert denied.status_code == 403

    doc_tok = client.post("/api/v1/auth/token", json={"role": "doctor"}).json()["access_token"]
    allowed = client.get("/api/v1/audit/logs", headers={"Authorization": f"Bearer {doc_tok}"})
    assert allowed.status_code == 200

    # 2. Patient Companion & WHO <60-day cascade
    patients = client.get("/api/v1/foundation/patients").json()
    pid = patients[0]["id"]
    comp = client.get(f"/api/v1/companion/patients/{pid}")
    assert comp.status_code == 200
    assert len(comp.json()["who_60_day_cascade"]["steps"]) == 5
    assert len(comp.json()["questions_for_next_doctor_visit"]) >= 3

    # 3. HL7 FHIR R4 Export & Import
    fhir = client.get(f"/api/v1/interop/fhir/patients/{pid}")
    assert fhir.status_code == 200
    bundle = fhir.json()
    assert bundle["resourceType"] == "Bundle"

    # Modify patient_code in bundle to test fresh FHIR import
    bundle["entry"][0]["resource"]["identifier"][0]["value"] = f"FHIR-{uuid.uuid4().hex[:6]}"
    imp = client.post("/api/v1/interop/fhir/import", json=bundle)
    assert imp.status_code == 201
    assert imp.json()["status"] == "imported"

    # 4. Trainable ML Risk Model
    trained = client.post("/api/v1/frontier/ml/train")
    assert trained.status_code == 200
    assert trained.json()["status"] == "trained"
    assert trained.json()["trained_samples"] >= 8

    ml_risk = client.get(f"/api/v1/frontier/ml/patients/{pid}/risk")
    assert ml_risk.status_code == 200
    assert 0.0 <= ml_risk.json()["ml_progression_probability"] <= 1.0


def test_bulk_csv_cohort_import_and_retrain(client: TestClient):
    import uuid

    code = f"CSV-{uuid.uuid4().hex[:6]}"
    csv_text = (
        "patient_code,full_name,age,cancer_type,stage,molecular_subtype,er_status,her2_status,ctdna_vaf_pct,esr1_mut,treatment_regimen,treatment_response\n"
        f"{code},CSV Patient,54,breast,Stage IIIA,Luminal B,Positive,Ultralow,2.6,true,T-DXd,Ongoing\n"
    )
    res = client.post("/api/v1/foundation/patients/import-csv", json={"csv_text": csv_text})
    assert res.status_code == 201
    assert res.json()["imported_count"] == 1

    # Duplicate import should be skipped cleanly
    dup = client.post("/api/v1/foundation/patients/import-csv", json={"csv_text": csv_text})
    assert dup.status_code == 201
    assert dup.json()["skipped_count"] == 1


def test_cohort_alerts_and_trial_matcher(client: TestClient):
    alerts = client.get("/api/v1/clinical-ai/alerts/cohort")
    assert alerts.status_code == 200
    assert alerts.json()["total_alerts"] >= 1

    br_patients = client.get("/api/v1/foundation/patients?cancer_type=breast").json()
    pid = br_patients[0]["id"]  # WO-BR-001 (ER+, PIK3CA+, ESR1+, HER2 1+)
    trials = client.get(f"/api/v1/precision/patients/{pid}/clinical-trials")
    assert trials.status_code == 200
    assert trials.json()["matched_trials_count"] >= 2
