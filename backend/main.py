import os
import uuid
from datetime import datetime, timezone
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from carbon_data import get_regions_with_forecast, recommend_optimal_route
from routing import classify_prompt, generate_smart_fallback_response
from storage import append_job, append_prompt, load_state

load_dotenv()

app = FastAPI(
    title="GreenCompute API",
    description="Sustainable AI Routing & Carbon-Aware Compute Scheduling Backend",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EcoPromptRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=4000)
    api_provider: Optional[str] = Field(default="auto", description="auto | openai | gemini | simulation")
    api_key: Optional[str] = Field(default=None)


class GreenRoutePreviewRequest(BaseModel):
    kwh_demand: float = Field(default=120.0, ge=1.0, le=50000.0)
    max_delay_hours: int = Field(default=12, ge=0, le=23)
    allow_region_shift: bool = Field(default=True)


class GreenRouteScheduleRequest(GreenRoutePreviewRequest):
    job_name: str = Field(..., min_length=2, max_length=120)
    job_type: str = Field(default="Model Training")


async def call_external_llm(prompt: str, tier: str, provider: str, api_key: Optional[str]) -> Optional[tuple[str, str]]:
    openai_key = api_key if provider == "openai" and api_key else os.getenv("OPENAI_API_KEY")
    gemini_key = api_key if provider == "gemini" and api_key else os.getenv("GEMINI_API_KEY")

    if provider == "simulation":
        return None

    use_openai = (provider == "openai" and openai_key) or (provider == "auto" and openai_key)
    use_gemini = (provider == "gemini" and gemini_key) or (provider == "auto" and not use_openai and gemini_key)

    if use_openai:
        model = "gpt-4o-mini" if tier == "small" else "gpt-4o"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {openai_key}"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": "You are GreenCompute EcoPrompt, a concise, helpful AI assistant."},
                            {"role": "user", "content": prompt},
                        ],
                        "max_tokens": 350 if tier == "small" else 700,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["choices"][0]["message"]["content"], f"OpenAI · {model}"
        except Exception:
            return None

    if use_gemini:
        model = "gemini-2.0-flash-lite" if tier == "small" else "gemini-2.5-pro"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return text, f"Gemini · {model}"
        except Exception:
            return None

    return None


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "GreenCompute API", "version": "1.0.0"}


@app.post("/api/ecoprompt")
async def run_ecoprompt(req: EcoPromptRequest):
    decision = classify_prompt(req.prompt)
    live_result = await call_external_llm(
        prompt=req.prompt,
        tier=decision["tier"],
        provider=req.api_provider or "auto",
        api_key=req.api_key,
    )

    if live_result:
        answer, live_model = live_result
        mode = "live_api"
        model_label = live_model
    else:
        answer = generate_smart_fallback_response(req.prompt, decision["tier"], decision["selected_model"])
        mode = "smart_simulation"
        model_label = decision["selected_model"]

    record = {
        "id": f"p-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt": req.prompt,
        "tier": decision["tier"],
        "selected_model": model_label,
        "complexity_score": decision["complexity_score"],
        "energy_wh": decision["energy_wh"],
        "baseline_wh": decision["baseline_wh"],
        "energy_saved_wh": decision["energy_saved_wh"],
        "co2_saved_g": decision["co2_saved_g"],
        "cost_saved_usd": decision["cost_saved_usd"],
    }
    append_prompt(record)

    return {
        **decision,
        "selected_model": model_label,
        "mode": mode,
        "answer": answer,
        "record": record,
    }


@app.get("/api/greenroute/regions")
def list_regions():
    return {"regions": get_regions_with_forecast()}


@app.post("/api/greenroute/preview")
def preview_greenroute(req: GreenRoutePreviewRequest):
    return recommend_optimal_route(
        kwh_demand=req.kwh_demand,
        max_delay_hours=req.max_delay_hours,
        allow_region_shift=req.allow_region_shift,
    )


@app.post("/api/greenroute/schedule")
def schedule_greenroute(req: GreenRouteScheduleRequest):
    rec = recommend_optimal_route(
        kwh_demand=req.kwh_demand,
        max_delay_hours=req.max_delay_hours,
        allow_region_shift=req.allow_region_shift,
    )
    opt = rec["optimal"]
    job_record = {
        "id": f"job-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "job_name": req.job_name,
        "job_type": req.job_type,
        "kwh_demand": req.kwh_demand,
        "region_id": opt["region_id"],
        "region_name": opt["region_name"],
        "scheduled_time": opt["scheduled_time"],
        "carbon_intensity": opt["carbon_intensity"],
        "energy_saved_kwh": rec["energy_saved_kwh"],
        "co2_saved_kg": rec["co2_saved_kg"],
        "reduction_pct": rec["reduction_pct"],
        "status": "Scheduled",
    }
    append_job(job_record)
    return {"job": job_record, "recommendation": rec}


@app.get("/api/dashboard")
def get_dashboard():
    state = load_state()
    prompts = state.get("prompts", [])
    jobs = state.get("jobs", [])
    daily_history = state.get("daily_history", [])

    prompt_energy_saved_kwh = sum(p.get("energy_saved_wh", 0.0) for p in prompts) / 1000.0
    prompt_co2_saved_kg = sum(p.get("co2_saved_g", 0.0) for p in prompts) / 1000.0
    prompt_cost_saved = sum(p.get("cost_saved_usd", 0.0) for p in prompts)

    job_energy_saved_kwh = sum(j.get("energy_saved_kwh", 0.0) for j in jobs)
    job_co2_saved_kg = sum(j.get("co2_saved_kg", 0.0) for j in jobs)

    hist_energy_kwh = sum(d.get("energy_saved_kwh", 0.0) for d in daily_history)
    hist_co2_kg = sum(d.get("co2_saved_kg", 0.0) for d in daily_history)

    total_energy_saved_kwh = round(hist_energy_kwh + prompt_energy_saved_kwh + job_energy_saved_kwh, 2)
    total_co2_saved_kg = round(hist_co2_kg + prompt_co2_saved_kg + job_co2_saved_kg, 2)
    total_cost_saved_usd = round(184.50 + prompt_cost_saved + job_energy_saved_kwh * 0.089, 2)

    small_count = sum(d.get("small_prompts", 0) for d in daily_history) + sum(1 for p in prompts if p.get("tier") == "small")
    large_count = sum(d.get("large_prompts", 0) for d in daily_history) + sum(1 for p in prompts if p.get("tier") == "large")
    total_prompts = small_count + large_count
    eco_route_rate = round((small_count / total_prompts) * 100, 1) if total_prompts > 0 else 0.0

    # Append live today point to chart series
    today_point = {
        "day": "Today (Live)",
        "energy_saved_kwh": round(prompt_energy_saved_kwh + job_energy_saved_kwh, 2),
        "co2_saved_kg": round(prompt_co2_saved_kg + job_co2_saved_kg, 2),
        "small_prompts": sum(1 for p in prompts if p.get("tier") == "small"),
        "large_prompts": sum(1 for p in prompts if p.get("tier") == "large"),
    }
    trend_series = daily_history + [today_point]

    # Regional breakdown from scheduled jobs
    region_map = {}
    for j in jobs:
        rname = j.get("region_name", "Unknown")
        region_map[rname] = round(region_map.get(rname, 0.0) + j.get("co2_saved_kg", 0.0), 2)
    region_breakdown = [{"region": k, "co2_saved_kg": v} for k, v in region_map.items()]

    return {
        "kpis": {
            "total_energy_saved_kwh": total_energy_saved_kwh,
            "total_co2_saved_kg": total_co2_saved_kg,
            "total_cost_saved_usd": total_cost_saved_usd,
            "eco_route_rate_pct": eco_route_rate,
            "trees_equivalent": round(total_co2_saved_kg / 21.77, 1),
            "total_prompts_routed": total_prompts,
            "scheduled_jobs_count": len(jobs),
        },
        "model_split": [
            {"name": "EcoMini-7B (Small)", "value": small_count, "color": "#10b981"},
            {"name": "Frontier-400B (Large)", "value": large_count, "color": "#38bdf8"},
        ],
        "trend_series": trend_series,
        "region_breakdown": region_breakdown,
        "recent_prompts": prompts[:8],
        "recent_jobs": jobs[:8],
    }
