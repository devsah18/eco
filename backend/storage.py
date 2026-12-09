import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List

DATA_FILE = Path(__file__).parent / "greencompute_state.json"

DEFAULT_STATE: Dict[str, Any] = {
    "prompts": [
        {
            "id": "p-seed-1",
            "timestamp": "2026-12-09T10:15:00Z",
            "prompt": "What is Artificial Intelligence? Give main types.",
            "tier": "small",
            "selected_model": "EcoMini-7B (Small)",
            "complexity_score": 0.14,
            "energy_wh": 0.21,
            "baseline_wh": 3.25,
            "energy_saved_wh": 3.04,
            "co2_saved_g": 1.28,
            "cost_saved_usd": 0.00836,
        },
        {
            "id": "p-seed-2",
            "timestamp": "2026-12-09T11:30:00Z",
            "prompt": "Design a distributed Kubernetes microservice architecture with Kafka and Python FastAPI.",
            "tier": "large",
            "selected_model": "Frontier-400B (Large)",
            "complexity_score": 0.86,
            "energy_wh": 4.10,
            "baseline_wh": 4.10,
            "energy_saved_wh": 0.0,
            "co2_saved_g": 0.0,
            "cost_saved_usd": 0.0,
        },
        {
            "id": "p-seed-3",
            "timestamp": "2026-12-09T13:05:00Z",
            "prompt": "Summarize GHG Protocol Scope 3 emissions in 3 bullet points.",
            "tier": "small",
            "selected_model": "EcoMini-7B (Small)",
            "complexity_score": 0.22,
            "energy_wh": 0.23,
            "baseline_wh": 3.25,
            "energy_saved_wh": 3.02,
            "co2_saved_g": 1.27,
            "cost_saved_usd": 0.00836,
        },
    ],
    "jobs": [
        {
            "id": "job-seed-1",
            "timestamp": "2026-12-09T09:00:00Z",
            "job_name": "Nightly Embedding Refresh",
            "job_type": "Vector Embeddings",
            "kwh_demand": 140.0,
            "region_id": "eu-north-1",
            "region_name": "Stockholm, Sweden",
            "scheduled_time": "03:00 UTC",
            "carbon_intensity": 20,
            "energy_saved_kwh": 16.8,
            "co2_saved_kg": 59.98,
            "reduction_pct": 94.6,
            "status": "Scheduled",
        },
        {
            "id": "job-seed-2",
            "timestamp": "2026-12-09T12:20:00Z",
            "job_name": "LLM Fine-Tuning v4.2",
            "job_type": "Model Training",
            "kwh_demand": 420.0,
            "region_id": "ca-central-1",
            "region_name": "Montreal, Canada",
            "scheduled_time": "05:00 UTC",
            "carbon_intensity": 23,
            "energy_saved_kwh": 42.0,
            "co2_saved_kg": 179.09,
            "reduction_pct": 94.2,
            "status": "Running",
        },
    ],
    "daily_history": [
        {"day": "Dec 03", "energy_saved_kwh": 82.4, "co2_saved_kg": 39.1, "small_prompts": 410, "large_prompts": 115},
        {"day": "Dec 04", "energy_saved_kwh": 96.2, "co2_saved_kg": 46.8, "small_prompts": 465, "large_prompts": 122},
        {"day": "Dec 05", "energy_saved_kwh": 118.5, "co2_saved_kg": 58.2, "small_prompts": 520, "large_prompts": 130},
        {"day": "Dec 06", "energy_saved_kwh": 105.0, "co2_saved_kg": 51.4, "small_prompts": 490, "large_prompts": 118},
        {"day": "Dec 07", "energy_saved_kwh": 142.8, "co2_saved_kg": 71.0, "small_prompts": 612, "large_prompts": 140},
        {"day": "Dec 08", "energy_saved_kwh": 164.3, "co2_saved_kg": 83.5, "small_prompts": 685, "large_prompts": 148},
    ],
}


def load_state() -> Dict[str, Any]:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    save_state(DEFAULT_STATE)
    return json.loads(json.dumps(DEFAULT_STATE))


def save_state(state: Dict[str, Any]) -> None:
    DATA_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def append_prompt(record: Dict[str, Any]) -> None:
    state = load_state()
    state["prompts"].insert(0, record)
    state["prompts"] = state["prompts"][:50]
    save_state(state)


def append_job(record: Dict[str, Any]) -> None:
    state = load_state()
    state["jobs"].insert(0, record)
    state["jobs"] = state["jobs"][:50]
    save_state(state)
