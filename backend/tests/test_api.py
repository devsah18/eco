import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app  # noqa: E402
from energy_meter import energy_meter  # noqa: E402
from routing import analyze_prompt_complexity  # noqa: E402

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "3.0.0"
    assert "ai_providers" in body
    assert "carbon_providers" in body


def test_prompt_complexity_routing():
    simple = analyze_prompt_complexity("What is Artificial Intelligence? Explain briefly.")
    assert simple["tier"] == "small"
    assert simple["complexity_score"] < 0.18

    medium_q = analyze_prompt_complexity(
        "Explain the differences between supervised and unsupervised machine learning in Python."
    )
    assert medium_q["tier"] == "medium"

    complex_q = analyze_prompt_complexity(
        "Design a distributed Kubernetes microservice architecture with Kafka, Python FastAPI, "
        "and prove the time complexity of the dynamic programming batch scheduler."
    )
    assert complex_q["tier"] == "large"
    assert complex_q["complexity_score"] >= 0.55


def test_defensible_energy_and_carbon_formula():
    rec = energy_meter.measure(
        provider="openai",
        model_id="gpt-4o-mini",
        tier="lightweight",
        input_tokens=1000,
        output_tokens=1000,
        request_duration_ms=120.0,
        region_id="eu-north-1",
        grid_carbon_intensity=24.0,
        is_live_api=True,
    )
    # 0.12 + 0.36 = 0.48 Wh = 0.00048 kWh
    assert rec.energy_wh == 0.48
    assert rec.energy_kwh == 0.00048
    # CO2e (kg) = 0.00048 * 24 / 1000 = 0.00001152 -> rounded 7 decimals
    assert abs(rec.co2_kg - (0.00048 * 24.0 / 1000.0)) < 1e-6
    assert rec.measurement_type == "estimated"


def test_ecoprompt_endpoint_and_dashboard_update():
    res = client.post(
        "/api/ecoprompt",
        headers={"Authorization": "Bearer local-demo-token"},
        json={"prompt": "What is Artificial Intelligence?", "region_id": "eu-north-1"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["execution"]["tier"] == "small"
    assert data["energy"]["measurement_type"] in ("estimated", "simulated_demo")

    dash = client.get("/api/dashboard", headers={"Authorization": "Bearer local-demo-token"})
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_prompts_routed"] >= 1
    assert "before_vs_after" in dash.json()


def test_greenroute_constraints_enforcement():
    # EU residency + 60ms latency should pick Stockholm or London, never us-east-1
    res = client.post(
        "/api/greenroute/preview",
        json={
            "kwh_demand": 200,
            "max_delay_hours": 12,
            "allow_region_shift": True,
            "preferred_region": "us-east-1",
            "max_latency_ms": 60,
            "data_residency": "EU",
            "priority": "carbon",
        },
    )
    assert res.status_code == 200
    opt = res.json()["optimal"]
    assert opt["residency"] == "EU"
    assert opt["latency_ms"] <= 60
    assert res.json()["execution_mode"] == "recommendation_only"
    assert res.json()["cloud_executed"] is False

    # Impossible constraint (CA residency with 10ms max latency) -> 422
    bad = client.post(
        "/api/greenroute/preview",
        json={
            "kwh_demand": 200,
            "max_delay_hours": 12,
            "allow_region_shift": True,
            "preferred_region": "us-east-1",
            "max_latency_ms": 10,
            "data_residency": "CA",
            "priority": "carbon",
        },
    )
    assert bad.status_code == 422


def test_unauthorized_and_org_isolation():
    # Forged bearer token must be rejected
    bad_auth = client.get("/api/auth/me", headers={"Authorization": "Bearer forged-invalid-token"})
    assert bad_auth.status_code == 401

    # Accessing another org ID must return 403
    bad_org = client.get(
        "/api/dashboard",
        headers={
            "Authorization": "Bearer local-demo-token",
            "X-Organization-Id": "99999999-9999-9999-9999-999999999999",
        },
    )
    assert bad_org.status_code == 403
