import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ai_providers  # noqa: E402
import carbon_data  # noqa: E402
import routing  # noqa: E402
from baseline_engine import build_counterfactual_comparison  # noqa: E402
from config import settings  # noqa: E402
from energy_meter import energy_meter  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


def test_three_tier_routing_categories():
    simple = routing.analyze_prompt_complexity("Define photosynthesis in one sentence.")
    assert simple["tier"] == "small"

    medium = routing.analyze_prompt_complexity(
        "Explain the differences between REST and GraphQL APIs in Python FastAPI."
    )
    assert medium["tier"] == "medium"

    complex_p = routing.analyze_prompt_complexity(
        "Design a distributed Kubernetes microservice architecture with Kafka, Python FastAPI, "
        "and prove the time complexity of the dynamic programming batch scheduler."
    )
    assert complex_p["tier"] == "large"


def test_energy_estimation_and_measurement_separation():
    # 1. Estimated record (live API token counts, no direct hardware telemetry)
    est = energy_meter.measure(
        provider="gemini",
        model_id="gemini-3.5-flash-lite",
        tier="small",
        input_tokens=1000,
        output_tokens=1000,
        request_duration_ms=95.0,
        region_id="eu-north-1",
        grid_carbon_intensity=24.0,
        is_live_api=True,
        classifier_telemetry={
            "is_live_api": True,
            "model_id": "gemini-3.5-flash-lite",
            "input_tokens": 100,
            "output_tokens": 20,
        },
        baseline_model_id="gemini-4-carbon",
    )
    # Inference: 0.045 + 0.135 = 0.18 Wh
    # Classifier: 0.1 * 0.045 + 0.02 * 0.135 = 0.0045 + 0.0027 = 0.0072 Wh
    assert est.inference_energy_wh == 0.18
    assert est.classifier_energy_wh == 0.0072
    assert est.energy_wh == 0.1872
    assert est.measured_energy_kwh is None
    assert est.measurement_type == "estimated"
    assert "do not provide exact electricity measurements" in est.exact_measurement_disclaimer

    # 2. Directly measured record (hardware telemetry kWh provided)
    meas = energy_meter.measure(
        provider="gemini",
        model_id="gemini-3.5-flash-lite",
        tier="small",
        input_tokens=1000,
        output_tokens=1000,
        request_duration_ms=95.0,
        region_id="eu-north-1",
        grid_carbon_intensity=24.0,
        is_live_api=True,
        telemetry_kwh=0.0005,
        baseline_model_id="gemini-4-carbon",
    )
    assert meas.measurement_type == "measured"
    assert meas.measured_energy_kwh == 0.0005
    assert meas.uncertainty_pct == 5.0

    # 3. Simulated demo record
    sim = energy_meter.measure(
        provider="gemini",
        model_id="gemini-3.5-flash-lite",
        tier="small",
        input_tokens=10,
        output_tokens=75,
        request_duration_ms=38.0,
        region_id="us-east-1",
        grid_carbon_intensity=365.0,
        is_live_api=False,
    )
    assert sim.measurement_type == "simulated_demo"
    assert "simulated_demo" in sim.provider


def test_counterfactual_before_after_co2_calculation():
    rec = energy_meter.measure(
        provider="gemini",
        model_id="gemini-3.5-flash-lite",
        tier="small",
        input_tokens=1000,
        output_tokens=1000,
        request_duration_ms=100.0,
        region_id="us-east-1",
        grid_carbon_intensity=400.0,
        is_live_api=True,
        baseline_model_id="gemini-4-carbon",
    )
    cmp = build_counterfactual_comparison(
        energy_rec=rec,
        baseline_model_id="gemini-4-carbon",
        routed_tier="small",
        escalated=False,
        classifier_model="gemini-3.5-flash-lite",
    )
    # Before: (0.82 + 2.46) = 3.28 Wh = 0.00328 kWh * 400 / 1000 = 0.001312 kg
    assert abs(cmp["before"]["energy_wh"] - 3.28) < 1e-4
    assert abs(cmp["before"]["co2_kg"] - 0.001312) < 1e-6
    # After: 0.18 Wh = 0.00018 kWh * 400 / 1000 = 0.000072 kg
    assert abs(cmp["after"]["energy_wh"] - 0.18) < 1e-4
    assert abs(cmp["after"]["co2_kg"] - 0.000072) < 1e-6
    expected_saved = 0.001312 - 0.000072
    expected_pct = (expected_saved / 0.001312) * 100.0
    assert abs(cmp["savings"]["co2_saved_kg"] - expected_saved) < 1e-6
    assert abs(cmp["savings"]["reduction_pct"] - expected_pct) < 0.05


@pytest.mark.asyncio
async def test_gemini_api_and_quality_escalation_overhead():
    # Mock Gemini Flash-Lite returning inadequate short answer, then Gemini Flash returning full answer
    call_count = 0

    async def fake_call_gemini(prompt: str, model_id: str, tier: str):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return {
                "provider": "gemini",
                "model_id": model_id,
                "answer": "Unable to help.",
                "input_tokens": 50,
                "output_tokens": 5,
                "latency_ms": 40.0,
                "is_live_api": True,
                "response_mode": "live_ai",
            }
        return {
            "provider": "gemini",
            "model_id": model_id,
            "answer": "Here is a complete, detailed explanation of sustainable AI routing with examples.",
            "input_tokens": 50,
            "output_tokens": 120,
            "latency_ms": 110.0,
            "is_live_api": True,
            "response_mode": "live_ai",
        }

    with patch.object(settings, "GEMINI_API_KEY", "test-gemini-key"), \
         patch.object(ai_providers, "_call_gemini", side_effect=fake_call_gemini):
        res = await ai_providers.execute_routed_prompt(
            prompt="What is sustainable AI?",
            tier="small",
            rules=routing.DEFAULT_ROUTING_RULES,
        )

    assert res["is_live_api"] is True
    assert res["response_mode"] == "live_ai"
    assert res["escalated"] is True
    assert res["final_tier"] == "medium"
    assert len(res["attempts"]) == 2
    assert len(res["escalation_overhead"]) == 1
    assert res["total_input_tokens"] == 100
    assert res["total_output_tokens"] == 125
    assert res["total_latency_ms"] == 150.0


@pytest.mark.asyncio
async def test_carbon_api_integration_electricity_maps():
    carbon_data._CACHE.clear()
    mock_latest = MagicMock(status_code=200)
    mock_latest.json.return_value = {"carbonIntensity": 42.5, "datetime": "2026-12-10T05:00:00Z"}
    mock_pb = MagicMock(status_code=200)
    mock_pb.json.return_value = {"renewablePercentage": 91.2}
    mock_fc = MagicMock(status_code=200)
    mock_fc.json.return_value = {
        "forecast": [{"datetime": "2026-12-10T06:00:00Z", "carbonIntensity": 38.0}]
    }

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=[mock_latest, mock_pb, mock_fc])
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch.object(settings, "ELECTRICITY_MAPS_API_KEY", "test-em-key"), \
         patch("httpx.AsyncClient", return_value=mock_client):
        data = await carbon_data._fetch_electricity_maps_zone("SE-SE3")

    assert data is not None
    assert data["carbon_intensity"] == 42.5
    assert data["renewable_pct"] == 91.2
    assert data["data_mode"] == "live_api"
    assert len(data["forecast_24h"]) == 1
    carbon_data._CACHE.clear()


def test_dashboard_filters_and_report_export():
    dash = client.get(
        "/api/dashboard?range_preset=7d",
        headers={"Authorization": "Bearer local-demo-token"},
    )
    assert dash.status_code == 200
    body = dash.json()
    assert "total_electricity_kwh" in body["kpis"]
    assert "model_energy_comparison" in body
    assert body["date_filter"]["range_preset"] == "7d"

    export = client.post(
        "/api/dashboard/export",
        headers={"Authorization": "Bearer local-demo-token"},
        json={
            "report_name": "Q4 Sustainability Audit",
            "range_preset": "30d",
            "export_format": "json",
        },
    )
    assert export.status_code == 200
    assert export.json()["report"]["report_name"] == "Q4 Sustainability Audit"
