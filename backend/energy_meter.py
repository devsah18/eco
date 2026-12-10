from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List

# Documented per-1k-token energy coefficients (Wh / 1,000 tokens) based on
# published LLM inference benchmarks (Luccioni et al. 2023, IEA 2024, Jegham et al. 2025).
# Output tokens typically consume ~3x more energy than prefill input tokens.
# Note: Token counts alone do NOT provide exact hardware electricity measurements;
# these coefficients produce bounded estimates with explicit uncertainty percentages.
MODEL_ENERGY_PROFILES: Dict[str, Dict[str, Any]] = {
    "gemini-3.5-flash-lite": {
        "provider": "gemini",
        "tier": "small",
        "version": "3.5-flash-lite",
        "wh_per_1k_input": 0.045,
        "wh_per_1k_output": 0.135,
        "hardware": "Google Cloud TPU v5e Lite (PUE 1.10)",
        "uncertainty_pct": 25.0,
        "usd_per_1m_input": 0.075,
        "usd_per_1m_output": 0.30,
    },
    "gemini-4-hydrogen": {
        "provider": "gemini",
        "tier": "medium",
        "version": "4-hydrogen",
        "wh_per_1k_input": 0.11,
        "wh_per_1k_output": 0.33,
        "hardware": "Google Cloud TPU v5e / v6e Pod (PUE 1.10)",
        "uncertainty_pct": 25.0,
        "usd_per_1m_input": 0.15,
        "usd_per_1m_output": 0.60,
    },
    "gemini-4-neon": {
        "provider": "gemini",
        "tier": "large",
        "version": "4-neon",
        "wh_per_1k_input": 0.55,
        "wh_per_1k_output": 1.65,
        "hardware": "Google Cloud TPU v6e Reasoning Pod (PUE 1.10)",
        "uncertainty_pct": 28.0,
        "usd_per_1m_input": 1.00,
        "usd_per_1m_output": 5.00,
    },
    "gemini-4-carbon": {
        "provider": "gemini",
        "tier": "large",
        "version": "4-carbon",
        "wh_per_1k_input": 0.82,
        "wh_per_1k_output": 2.46,
        "hardware": "Google Cloud TPU v6e Frontier Pod (PUE 1.10)",
        "uncertainty_pct": 30.0,
        "usd_per_1m_input": 1.50,
        "usd_per_1m_output": 10.00,
    },
    "gemini-2.5-flash-lite": {
        "provider": "gemini",
        "tier": "small",
        "version": "2.5-flash-lite",
        "wh_per_1k_input": 0.05,
        "wh_per_1k_output": 0.15,
        "hardware": "Google Cloud TPU v5e Lite (PUE 1.10)",
        "uncertainty_pct": 25.0,
        "usd_per_1m_input": 0.10,
        "usd_per_1m_output": 0.40,
    },
    "gemini-2.5-flash": {
        "provider": "gemini",
        "tier": "medium",
        "version": "2.5-flash-stable",
        "wh_per_1k_input": 0.10,
        "wh_per_1k_output": 0.30,
        "hardware": "Google Cloud TPU v5e Pod (PUE 1.10)",
        "uncertainty_pct": 25.0,
        "usd_per_1m_input": 0.15,
        "usd_per_1m_output": 0.60,
    },
    "gemini-2.5-pro": {
        "provider": "gemini",
        "tier": "large",
        "version": "2.5-pro-stable",
        "wh_per_1k_input": 0.78,
        "wh_per_1k_output": 2.35,
        "hardware": "Google Cloud TPU v5p Pod (PUE 1.10)",
        "uncertainty_pct": 30.0,
        "usd_per_1m_input": 1.25,
        "usd_per_1m_output": 10.00,
    },
    "gpt-4o-mini": {
        "provider": "openai",
        "tier": "small",
        "version": "2024-07-18",
        "wh_per_1k_input": 0.12,
        "wh_per_1k_output": 0.36,
        "hardware": "Cloud GPU Cluster (H100/A100 TensorRT-LLM, PUE 1.15)",
        "uncertainty_pct": 25.0,
        "usd_per_1m_input": 0.15,
        "usd_per_1m_output": 0.60,
    },
    "gpt-4o": {
        "provider": "openai",
        "tier": "large",
        "version": "2024-11-20",
        "wh_per_1k_input": 0.85,
        "wh_per_1k_output": 2.55,
        "hardware": "Cloud Frontier GPU Pod (H100 SXM5, PUE 1.15)",
        "uncertainty_pct": 30.0,
        "usd_per_1m_input": 2.50,
        "usd_per_1m_output": 10.00,
    },
}

DEFAULT_SMALL_PROFILE = MODEL_ENERGY_PROFILES["gemini-3.5-flash-lite"]
DEFAULT_MEDIUM_PROFILE = MODEL_ENERGY_PROFILES["gemini-4-hydrogen"]
DEFAULT_LARGE_PROFILE = MODEL_ENERGY_PROFILES["gemini-4-carbon"]


def get_model_profile(model_id: str, tier: str = "medium", provider: str = "gemini") -> Dict[str, Any]:
    if model_id in MODEL_ENERGY_PROFILES:
        return MODEL_ENERGY_PROFILES[model_id]
    if provider == "openai":
        return MODEL_ENERGY_PROFILES["gpt-4o-mini"] if tier in ("small", "lightweight", "medium") else MODEL_ENERGY_PROFILES["gpt-4o"]
    if tier in ("small", "lightweight"):
        return DEFAULT_SMALL_PROFILE
    if tier == "medium":
        return DEFAULT_MEDIUM_PROFILE
    return DEFAULT_LARGE_PROFILE


def estimate_token_energy_wh(model_id: str, input_tokens: int, output_tokens: int, tier: str = "medium", provider: str = "gemini") -> float:
    profile = get_model_profile(model_id, tier=tier, provider=provider)
    wh = (max(0, input_tokens) / 1000.0) * profile["wh_per_1k_input"] + (max(0, output_tokens) / 1000.0) * profile["wh_per_1k_output"]
    return round(wh, 6)


def estimate_token_cost_usd(model_id: str, input_tokens: int, output_tokens: int, tier: str = "medium", provider: str = "gemini") -> float:
    profile = get_model_profile(model_id, tier=tier, provider=provider)
    cost = (max(0, input_tokens) / 1_000_000.0) * profile["usd_per_1m_input"] + (max(0, output_tokens) / 1_000_000.0) * profile["usd_per_1m_output"]
    return round(cost, 6)


@dataclass
class EnergyMeasurementRecord:
    provider: str
    model_id: str
    model_version: str
    input_tokens: int
    output_tokens: int
    hardware_info: str
    request_duration_ms: float
    inference_energy_wh: float
    classifier_energy_wh: float
    escalation_energy_wh: float
    energy_wh: float
    energy_kwh: float
    estimated_energy_kwh: float
    measured_energy_kwh: Optional[float]
    baseline_energy_wh: float
    energy_saved_wh: float
    region_id: str
    grid_carbon_intensity_gco2_kwh: float
    co2_kg: float
    baseline_co2_kg: float
    co2_saved_kg: float
    reduction_pct: float
    estimated_cost_usd: float
    classifier_cost_usd: float
    escalation_cost_usd: float
    baseline_cost_usd: float
    cost_saved_usd: float
    measurement_type: str  # "measured" | "estimated" | "simulated_demo"
    methodology: str
    uncertainty_pct: float
    exact_measurement_disclaimer: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EnergyEstimatorAdapter(ABC):
    @abstractmethod
    def measure(
        self,
        *,
        provider: str,
        model_id: str,
        tier: str,
        input_tokens: int,
        output_tokens: int,
        request_duration_ms: float,
        region_id: str,
        grid_carbon_intensity: float,
        is_live_api: bool,
        telemetry_kwh: Optional[float] = None,
        classifier_telemetry: Optional[Dict[str, Any]] = None,
        escalation_overhead: Optional[List[Dict[str, Any]]] = None,
        baseline_model_id: Optional[str] = None,
    ) -> EnergyMeasurementRecord:
        raise NotImplementedError


class TokenBasedEnergyAdapter(EnergyEstimatorAdapter):
    """Defensible token- and hardware-weighted energy estimation adapter."""

    def measure(
        self,
        *,
        provider: str,
        model_id: str,
        tier: str,
        input_tokens: int,
        output_tokens: int,
        request_duration_ms: float,
        region_id: str,
        grid_carbon_intensity: float,
        is_live_api: bool,
        telemetry_kwh: Optional[float] = None,
        classifier_telemetry: Optional[Dict[str, Any]] = None,
        escalation_overhead: Optional[List[Dict[str, Any]]] = None,
        baseline_model_id: Optional[str] = None,
    ) -> EnergyMeasurementRecord:
        profile = get_model_profile(model_id, tier=tier, provider=provider)
        resolved_baseline_id = baseline_model_id or (
            "gemini-4-carbon" if "gemini" in provider else "gpt-4o"
        )
        baseline_profile = get_model_profile(resolved_baseline_id, tier="large", provider=provider)

        inference_energy_wh = round(
            (input_tokens / 1000.0) * profile["wh_per_1k_input"]
            + (output_tokens / 1000.0) * profile["wh_per_1k_output"],
            4,
        )

        # Classifier energy (only non-zero when live classifier API was invoked)
        clf = classifier_telemetry or {}
        classifier_energy_wh = 0.0
        classifier_cost_usd = 0.0
        if clf.get("is_live_api"):
            clf_model = clf.get("model_id", "gemini-3.5-flash-lite")
            clf_in = int(clf.get("input_tokens", 0))
            clf_out = int(clf.get("output_tokens", 0))
            classifier_energy_wh = round(estimate_token_energy_wh(clf_model, clf_in, clf_out, tier="small", provider="gemini"), 4)
            classifier_cost_usd = estimate_token_cost_usd(clf_model, clf_in, clf_out, tier="small", provider="gemini")

        # Escalation overhead (initial small/medium attempt before escalating)
        escalation_energy_wh = 0.0
        escalation_cost_usd = 0.0
        for att in (escalation_overhead or []):
            att_model = att.get("model_id", model_id)
            att_prov = att.get("provider", provider)
            att_tier = att.get("tier", "small")
            att_in = int(att.get("input_tokens", 0))
            att_out = int(att.get("output_tokens", 0))
            escalation_energy_wh += estimate_token_energy_wh(att_model, att_in, att_out, tier=att_tier, provider=att_prov)
            escalation_cost_usd += estimate_token_cost_usd(att_model, att_in, att_out, tier=att_tier, provider=att_prov)
        escalation_energy_wh = round(escalation_energy_wh, 4)
        escalation_cost_usd = round(escalation_cost_usd, 6)

        estimated_total_wh = round(inference_energy_wh + classifier_energy_wh + escalation_energy_wh, 4)
        estimated_energy_kwh = round(estimated_total_wh / 1000.0, 7)

        if telemetry_kwh is not None:
            measured_energy_kwh: Optional[float] = round(max(0.0, telemetry_kwh), 7)
            energy_kwh = measured_energy_kwh
            energy_wh = round(energy_kwh * 1000.0, 4)
            measurement_type = "measured"
            uncertainty_pct = 5.0
            methodology = (
                "Direct infrastructure telemetry (kWh) multiplied by regional grid carbon intensity "
                "(CO2e kg = kWh * gCO2e/kWh / 1000)."
            )
        else:
            measured_energy_kwh = None
            energy_wh = estimated_total_wh
            energy_kwh = estimated_energy_kwh
            measurement_type = "estimated" if is_live_api else "simulated_demo"
            uncertainty_pct = float(profile["uncertainty_pct"])
            methodology = (
                "Token-weighted inference model (prefill + decode Wh/1k tokens * PUE) "
                "including classifier & escalation overhead, using documented academic/IEA benchmarks. "
                + ("Live provider token counts." if is_live_api else "Simulated demo token counts (no live API key).")
            )

        baseline_energy_wh = round(
            (input_tokens / 1000.0) * baseline_profile["wh_per_1k_input"]
            + (output_tokens / 1000.0) * baseline_profile["wh_per_1k_output"],
            4,
        )
        energy_saved_wh = round(max(0.0, baseline_energy_wh - energy_wh), 4)

        # Documented formula: CO2e (kg) = Energy (kWh) * Carbon intensity (gCO2e/kWh) / 1000
        co2_kg = round((energy_kwh * grid_carbon_intensity) / 1000.0, 7)
        baseline_co2_kg = round(((baseline_energy_wh / 1000.0) * grid_carbon_intensity) / 1000.0, 7)
        co2_saved_kg = round(max(0.0, baseline_co2_kg - co2_kg), 7)
        reduction_pct = round((co2_saved_kg / baseline_co2_kg) * 100.0, 2) if baseline_co2_kg > 0 else 0.0

        inf_cost = estimate_token_cost_usd(model_id, input_tokens, output_tokens, tier=tier, provider=provider)
        est_cost = round(inf_cost + classifier_cost_usd + escalation_cost_usd, 6)
        base_cost = estimate_token_cost_usd(resolved_baseline_id, input_tokens, output_tokens, tier="large", provider=provider)
        cost_saved = round(max(0.0, base_cost - est_cost), 6)

        disclaimer = (
            "Direct hardware telemetry recorded."
            if measurement_type == "measured"
            else "Token counts alone do not provide exact electricity measurements; energy values are bounded estimates (±"
            f"{uncertainty_pct:.0f}%)."
        )

        return EnergyMeasurementRecord(
            provider=provider if is_live_api else f"{provider} (simulated_demo)",
            model_id=model_id,
            model_version=profile["version"],
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            hardware_info=profile["hardware"],
            request_duration_ms=round(request_duration_ms, 2),
            inference_energy_wh=inference_energy_wh,
            classifier_energy_wh=classifier_energy_wh,
            escalation_energy_wh=escalation_energy_wh,
            energy_wh=energy_wh,
            energy_kwh=energy_kwh,
            estimated_energy_kwh=estimated_energy_kwh,
            measured_energy_kwh=measured_energy_kwh,
            baseline_energy_wh=baseline_energy_wh,
            energy_saved_wh=energy_saved_wh,
            region_id=region_id,
            grid_carbon_intensity_gco2_kwh=grid_carbon_intensity,
            co2_kg=co2_kg,
            baseline_co2_kg=baseline_co2_kg,
            co2_saved_kg=co2_saved_kg,
            reduction_pct=reduction_pct,
            estimated_cost_usd=est_cost,
            classifier_cost_usd=classifier_cost_usd,
            escalation_cost_usd=escalation_cost_usd,
            baseline_cost_usd=base_cost,
            cost_saved_usd=cost_saved,
            measurement_type=measurement_type,
            methodology=methodology,
            uncertainty_pct=uncertainty_pct,
            exact_measurement_disclaimer=disclaimer,
        )


class CodeCarbonAdapter(TokenBasedEnergyAdapter):
    """Adapter ready for direct CodeCarbon / hardware RAPL telemetry when running self-hosted models."""

    def measure_with_codecarbon_if_available(self, **kwargs) -> EnergyMeasurementRecord:
        # In cloud-hosted API mode, direct hardware RAPL is unavailable; delegate to token estimator.
        # Self-hosted GPU deployments can pass `telemetry_kwh` from CodeCarbon EmissionsTracker.
        return self.measure(**kwargs)


energy_meter = CodeCarbonAdapter()
