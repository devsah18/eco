import math
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
import httpx

from config import settings

# Regional metadata with Electricity Maps zone IDs and WattTime balancing authorities
REGION_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "eu-north-1",
        "name": "Stockholm, Sweden",
        "residency": "EU",
        "em_zone": "SE-SE3",
        "wt_region": "SE",
        "provider": "AWS Europe (Stockholm)",
        "pue": 1.12,
        "latency_ms": 48,
        "base_cost_per_kwh": 0.065,
        "demo_carbon_intensity": 24,
        "demo_renewable_pct": 96,
        "demo_source": "Hydro & Wind (Demo)",
        "phase_shift": 2,
    },
    {
        "id": "ca-central-1",
        "name": "Montreal, Canada",
        "residency": "CA",
        "em_zone": "CA-QC",
        "wt_region": "HQ",
        "provider": "AWS Canada (Central)",
        "pue": 1.14,
        "latency_ms": 42,
        "base_cost_per_kwh": 0.058,
        "demo_carbon_intensity": 28,
        "demo_renewable_pct": 95,
        "demo_source": "Hydroelectric (Demo)",
        "phase_shift": 5,
    },
    {
        "id": "us-west-2",
        "name": "Oregon, USA",
        "residency": "US",
        "em_zone": "US-NW-BPAT",
        "wt_region": "BPA",
        "provider": "AWS US West (Oregon)",
        "pue": 1.16,
        "latency_ms": 34,
        "base_cost_per_kwh": 0.072,
        "demo_carbon_intensity": 88,
        "demo_renewable_pct": 78,
        "demo_source": "Hydro & Solar (Demo)",
        "phase_shift": 8,
    },
    {
        "id": "eu-west-2",
        "name": "London, UK",
        "residency": "EU",
        "em_zone": "GB",
        "wt_region": "GB",
        "provider": "AWS Europe (London)",
        "pue": 1.18,
        "latency_ms": 39,
        "base_cost_per_kwh": 0.115,
        "demo_carbon_intensity": 148,
        "demo_renewable_pct": 64,
        "demo_source": "Offshore Wind & Nuclear (Demo)",
        "phase_shift": 1,
    },
    {
        "id": "us-east-1",
        "name": "Virginia, USA (Baseline)",
        "residency": "US",
        "em_zone": "US-MIDA-PJM",
        "wt_region": "PJM_ROANOKE",
        "provider": "AWS US East (N. Virginia)",
        "pue": 1.24,
        "latency_ms": 18,
        "base_cost_per_kwh": 0.089,
        "demo_carbon_intensity": 365,
        "demo_renewable_pct": 29,
        "demo_source": "Natural Gas & Nuclear (Demo)",
        "phase_shift": 11,
    },
    {
        "id": "ap-south-1",
        "name": "Mumbai, India",
        "residency": "APAC",
        "em_zone": "IN-WE",
        "wt_region": "IN",
        "provider": "AWS Asia Pacific (Mumbai)",
        "pue": 1.32,
        "latency_ms": 55,
        "base_cost_per_kwh": 0.082,
        "demo_carbon_intensity": 540,
        "demo_renewable_pct": 24,
        "demo_source": "Coal & Solar (Demo)",
        "phase_shift": 6,
    },
]

# Simple in-memory TTL cache + rate limit backoff
_CACHE: Dict[str, Tuple[float, Any]] = {}
_RATE_LIMIT_UNTIL: Dict[str, float] = {}


def _build_demo_forecast(base: float, shift: int) -> List[Dict[str, Any]]:
    forecast = []
    now_hour = datetime.now(timezone.utc).hour
    for offset in range(24):
        hour = (now_hour + offset) % 24
        wave = math.sin((hour - shift) * math.pi / 12.0) * 0.22
        intensity = max(12, round(base * (1.0 + wave)))
        forecast.append({
            "hour_offset": offset,
            "label": f"{hour:02d}:00 UTC",
            "carbon_intensity": intensity,
        })
    return forecast


async def _fetch_electricity_maps_zone(zone: str) -> Optional[Dict[str, Any]]:
    if not settings.ELECTRICITY_MAPS_API_KEY:
        return None
    if time.time() < _RATE_LIMIT_UNTIL.get("electricity_maps", 0):
        return None

    cache_key = f"em:{zone}"
    cached = _CACHE.get(cache_key)
    if cached and (time.time() - cached[0]) < settings.CARBON_CACHE_TTL_SECONDS:
        return cached[1]

    headers = {"auth-token": settings.ELECTRICITY_MAPS_API_KEY}
    async with httpx.AsyncClient(timeout=8.0) as client:
        latest_resp = await client.get(
            f"https://api.electricitymap.org/v3/carbon-intensity/latest?zone={zone}",
            headers=headers,
        )
        if latest_resp.status_code == 429:
            _RATE_LIMIT_UNTIL["electricity_maps"] = time.time() + 120
            return None
        if latest_resp.status_code != 200:
            return None

        latest = latest_resp.json()
        intensity = latest.get("carbonIntensity")
        if intensity is None:
            return None

        renewable_pct = None
        try:
            pb_resp = await client.get(
                f"https://api.electricitymap.org/v3/power-breakdown/latest?zone={zone}",
                headers=headers,
            )
            if pb_resp.status_code == 200:
                pb = pb_resp.json()
                if pb.get("renewablePercentage") is not None:
                    renewable_pct = round(float(pb["renewablePercentage"]), 1)
        except Exception:
            pass

        forecast_list = []
        try:
            fc_resp = await client.get(
                f"https://api.electricitymap.org/v3/carbon-intensity/forecast?zone={zone}",
                headers=headers,
            )
            if fc_resp.status_code == 200:
                fc_data = fc_resp.json().get("forecast", [])
                for idx, item in enumerate(fc_data[:24]):
                    dt_str = item.get("datetime", "")
                    label = dt_str[11:16] + " UTC" if len(dt_str) >= 16 else f"+{idx}h"
                    forecast_list.append({
                        "hour_offset": idx,
                        "label": label,
                        "carbon_intensity": round(float(item.get("carbonIntensity", intensity))),
                    })
        except Exception:
            pass

        result = {
            "carbon_intensity": round(float(intensity), 1),
            "renewable_pct": renewable_pct,
            "data_source": "Electricity Maps API v3",
            "data_mode": "live_api",
            "last_updated": latest.get("datetime") or datetime.now(timezone.utc).isoformat(),
            "forecast_24h": forecast_list,
        }
        _CACHE[cache_key] = (time.time(), result)
        return result


async def _fetch_watttime_token() -> Optional[str]:
    if not (settings.WATTTIME_USERNAME and settings.WATTTIME_PASSWORD):
        return None
    cached = _CACHE.get("wt:token")
    if cached and (time.time() - cached[0]) < 1500:
        return cached[1]
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(
            "https://api.watttime.org/login",
            auth=(settings.WATTTIME_USERNAME, settings.WATTTIME_PASSWORD),
        )
        if resp.status_code == 200:
            token = resp.json().get("token")
            if token:
                _CACHE["wt:token"] = (time.time(), token)
                return token
    return None


async def _fetch_watttime_region(wt_region: str) -> Optional[Dict[str, Any]]:
    if time.time() < _RATE_LIMIT_UNTIL.get("watttime", 0):
        return None
    cache_key = f"wt:{wt_region}"
    cached = _CACHE.get(cache_key)
    if cached and (time.time() - cached[0]) < settings.CARBON_CACHE_TTL_SECONDS:
        return cached[1]

    token = await _fetch_watttime_token()
    if not token:
        return None

    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(
            f"https://api.watttime.org/v3/signal-index?region={wt_region}&signal_type=co2_moer",
            headers=headers,
        )
        if resp.status_code == 429:
            _RATE_LIMIT_UNTIL["watttime"] = time.time() + 120
            return None
        if resp.status_code != 200:
            return None
        data = resp.json().get("data", [])
        if not data:
            return None
        latest = data[0]
        # WattTime MOER in lbs CO2/MWh -> convert to gCO2/kWh (1 lb/MWh = 0.453592 g/kWh)
        moer_value = latest.get("value")
        if moer_value is None:
            return None
        intensity = round(float(moer_value) * 0.453592, 1)
        result = {
            "carbon_intensity": intensity,
            "renewable_pct": None,  # WattTime MOER does not directly provide renewable %
            "data_source": "WattTime API v3 (co2_moer)",
            "data_mode": "live_api",
            "last_updated": latest.get("point_time") or datetime.now(timezone.utc).isoformat(),
            "forecast_24h": [],
        }
        _CACHE[cache_key] = (time.time(), result)
        return result


async def get_regions_with_forecast() -> List[Dict[str, Any]]:
    enriched: List[Dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    for r in REGION_CATALOG:
        live_data = None
        try:
            live_data = await _fetch_electricity_maps_zone(r["em_zone"])
            if live_data is None:
                live_data = await _fetch_watttime_region(r["wt_region"])
        except Exception:
            live_data = None

        if live_data:
            intensity = live_data["carbon_intensity"]
            renewable_pct = live_data["renewable_pct"]
            data_source = live_data["data_source"]
            data_mode = "live_api"
            last_updated = live_data["last_updated"]
            forecast_source = "live_api" if live_data["forecast_24h"] else "estimated_from_live_intensity"
            forecast = live_data["forecast_24h"] or _build_demo_forecast(intensity, r["phase_shift"])
            primary_source = "Live Grid Telemetry"
        else:
            intensity = r["demo_carbon_intensity"]
            renewable_pct = r["demo_renewable_pct"]
            data_source = "Simulated Demo Baseline (No live carbon API key)"
            data_mode = "simulated_demo"
            last_updated = now_iso
            forecast_source = "simulated_demo"
            forecast = _build_demo_forecast(intensity, r["phase_shift"])
            primary_source = r["demo_source"]

        try:
            updated_dt = datetime.fromisoformat(last_updated.replace("Z", "+00:00"))
            freshness_seconds = max(0, int((datetime.now(timezone.utc) - updated_dt).total_seconds()))
        except Exception:
            freshness_seconds = 0

        best_slot = min(forecast, key=lambda x: x["carbon_intensity"])
        enriched.append({
            "id": r["id"],
            "name": r["name"],
            "residency": r["residency"],
            "em_zone": r["em_zone"],
            "wt_region": r["wt_region"],
            "provider": r["provider"],
            "pue": r["pue"],
            "latency_ms": r["latency_ms"],
            "base_cost_per_kwh": r["base_cost_per_kwh"],
            "carbon_intensity": intensity,
            "renewable_pct": renewable_pct,
            "primary_source": primary_source,
            "data_source": data_source,
            "data_mode": data_mode,
            "forecast_source": forecast_source,
            "last_updated": last_updated,
            "freshness_seconds": freshness_seconds,
            "forecast_24h": forecast,
            "best_window": best_slot["label"],
            "best_window_intensity": best_slot["carbon_intensity"],
        })
    return enriched


async def recommend_optimal_route(
    *,
    kwh_demand: float,
    max_delay_hours: int,
    allow_region_shift: bool = True,
    preferred_region: str = "us-east-1",
    max_latency_ms: int = 100,
    data_residency: str = "any",
    priority: str = "carbon",  # carbon | balanced | cost | urgent
) -> Dict[str, Any]:
    regions = await get_regions_with_forecast()
    baseline_region = next((r for r in regions if r["id"] == preferred_region), regions[4])

    # Enforce hard user constraints (data residency, latency, region shift)
    candidates = []
    regional_comparison = []
    effective_delay = 0 if priority == "urgent" else max(0, min(23, max_delay_hours))

    for r in regions:
        exclusion_reasons = []
        if not allow_region_shift and r["id"] != baseline_region["id"]:
            exclusion_reasons.append("Region shift disabled")
        if data_residency != "any" and r["residency"] != data_residency:
            exclusion_reasons.append(f"Residency mismatch ({r['residency']} != {data_residency})")
        if r["latency_ms"] > max_latency_ms:
            exclusion_reasons.append(f"Latency {r['latency_ms']}ms > {max_latency_ms}ms limit")

        eligible = len(exclusion_reasons) == 0
        window = r["forecast_24h"][: effective_delay + 1]
        best_slot = min(window, key=lambda s: s["carbon_intensity"])
        eff_kwh = kwh_demand * r["pue"]
        est_co2 = (eff_kwh * best_slot["carbon_intensity"]) / 1000.0
        est_cost = eff_kwh * r["base_cost_per_kwh"]

        regional_comparison.append({
            "region_id": r["id"],
            "region_name": r["name"],
            "residency": r["residency"],
            "latency_ms": r["latency_ms"],
            "pue": r["pue"],
            "carbon_intensity": r["carbon_intensity"],
            "best_window": best_slot["label"],
            "best_window_intensity": best_slot["carbon_intensity"],
            "renewable_pct": r["renewable_pct"],
            "effective_kwh": round(eff_kwh, 2),
            "co2_kg": round(est_co2, 3),
            "estimated_cost_usd": round(est_cost, 2),
            "data_mode": r["data_mode"],
            "last_updated": r["last_updated"],
            "freshness_seconds": r["freshness_seconds"],
            "eligible": eligible,
            "exclusion_reason": "; ".join(exclusion_reasons) if exclusion_reasons else None,
        })

        if eligible:
            candidates.append(r)

    if not candidates:
        raise ValueError(
            f"No regions satisfy constraints (data_residency={data_residency}, "
            f"max_latency_ms={max_latency_ms}, allow_region_shift={allow_region_shift})."
        )

    best_option = None
    best_score = None

    for r in candidates:
        window = r["forecast_24h"][: effective_delay + 1]
        best_slot = min(window, key=lambda s: s["carbon_intensity"])
        effective_kwh = kwh_demand * r["pue"]
        co2_kg = (effective_kwh * best_slot["carbon_intensity"]) / 1000.0
        est_cost = effective_kwh * r["base_cost_per_kwh"]

        if priority == "cost":
            score = est_cost
        elif priority == "balanced":
            score = co2_kg * 0.65 + est_cost * 0.35
        else:
            score = co2_kg

        if best_score is None or score < best_score:
            best_score = score
            best_option = {
                "region_id": r["id"],
                "region_name": r["name"],
                "residency": r["residency"],
                "latency_ms": r["latency_ms"],
                "primary_source": r["primary_source"],
                "renewable_pct": r["renewable_pct"],
                "pue": r["pue"],
                "scheduled_time": best_slot["label"],
                "hour_offset": best_slot["hour_offset"],
                "carbon_intensity": best_slot["carbon_intensity"],
                "effective_kwh": round(effective_kwh, 2),
                "co2_kg": round(co2_kg, 3),
                "estimated_cost_usd": round(est_cost, 2),
                "data_source": r["data_source"],
                "data_mode": r["data_mode"],
                "last_updated": r["last_updated"],
            }

    baseline_effective_kwh = round(kwh_demand * baseline_region["pue"], 2)
    baseline_co2_kg = round((baseline_effective_kwh * baseline_region["carbon_intensity"]) / 1000.0, 3)
    energy_saved_kwh = round(max(0.0, baseline_effective_kwh - best_option["effective_kwh"]), 2)
    co2_saved_kg = round(max(0.0, baseline_co2_kg - best_option["co2_kg"]), 3)
    reduction_pct = round((co2_saved_kg / baseline_co2_kg) * 100, 1) if baseline_co2_kg > 0 else 0.0

    return {
        "execution_mode": "recommendation_only",
        "cloud_executed": False,
        "execution_notice": (
            "GreenCompute provides carbon-aware scheduling recommendations. "
            "Actual cloud workload migration requires connecting your AWS/GCP/Kubernetes executor."
        ),
        "constraints_applied": {
            "data_residency": data_residency,
            "max_latency_ms": max_latency_ms,
            "max_delay_hours": effective_delay,
            "allow_region_shift": allow_region_shift,
            "priority": priority,
        },
        "optimal": best_option,
        "baseline": {
            "region_id": baseline_region["id"],
            "region_name": baseline_region["name"],
            "carbon_intensity": baseline_region["carbon_intensity"],
            "effective_kwh": baseline_effective_kwh,
            "co2_kg": baseline_co2_kg,
        },
        "energy_saved_kwh": energy_saved_kwh,
        "co2_saved_kg": co2_saved_kg,
        "reduction_pct": reduction_pct,
        "regional_comparison": sorted(regional_comparison, key=lambda x: (not x["eligible"], x["co2_kg"])),
    }
