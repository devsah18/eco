from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

# Documented per-1k-token energy coefficients (Wh / 1,000 tokens) based on
# published LLM inference benchmarks (Luccioni et al. 2023, IEA 2024, Jegham et al. 2025).
# Output tokens typically consume ~3x more energy than prefill input tokens.
MODEL_ENERGY_PROFILES: Dict[str, Dict[str, Any]] = {
    "gpt-4o-mini": {
        "provider": "openai",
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
        "version": "2024-11-20",
        "wh_per_1k_input": 0.85,
        "wh_per_1k_output": 2.55,
        "hardware": "Cloud Frontier GPU Pod (H100 SXM5, PUE 1.15)",
        "uncertainty_pct": 30.0,
        "usd_per_1m_input": 2.50,
        "usd_per_1m_output": 10.00,
    },
    "gemini-2.5-flash": {
        "provider": "gemini",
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
        "version": "2.5-pro-stable",
        "wh_per_1k_input": 0.78,
        "wh_per_1k_output": 2.35,
        "hardware": "Google Cloud TPU v5p Pod (PUE 1.10)",
        "uncertainty_pct": 30.0,
        "usd_per_1m_input": 1.25,
        "usd_per_1m_output": 10.00,
    },
}

DEFAULT_LIGHT_PROFILE = MODEL_ENERGY_PROFILES["gpt-4o-mini"]
DEFAULT_ADV_PROFILE = MODEL_ENERGY_PROFILES["gpt-4o"]


@dataclass
class EnergyMeasurementRecord:
    provider: str
    model_id: str
    model_version: str
    input_tokens: int
    output_tokens: int
    hardware_info: str
    request_duration_ms: float
    energy_wh: float
    energy_kwh: float
    baseline_energy_wh: float
    energy_saved_wh: float
    region_id: str
    grid_carbon_intensity_gco2_kwh: float
    co2_kg: float
    baseline_co2_kg: float
    co2_saved_kg: float
    estimated_cost_usd: float
    baseline_cost_usd: float
    cost_saved_usd: float
    measurement_type: str  # "measured" | "estimated" | "simulated_demo"
    methodology: str
    uncertainty_pct: float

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
    ) -> EnergyMeasurementRecord:
        profile = MODEL_ENERGY_PROFILES.get(
            model_id,
            DEFAULT_LIGHT_PROFILE if tier == "lightweight" else DEFAULT_ADV_PROFILE,
        )
        baseline_profile = (
            MODEL_ENERGY_PROFILES.get("gemini-2.5-pro")
            if provider == "gemini"
            else MODEL_ENERGY_PROFILES["gpt-4o"]
        )

        if telemetry_kwh is not None:
            energy_kwh = max(0.0, telemetry_kwh)
            energy_wh = round(energy_kwh * 1000.0, 4)
            measurement_type = "measured"
            uncertainty_pct = 5.0
            methodology = (
                "Direct infrastructure telemetry (kWh) multiplied by regional grid carbon intensity "
                "(CO2e kg = kWh * gCO2e/kWh / 1000)."
            )
        else:
            energy_wh = round(
                (input_tokens / 1000.0) * profile["wh_per_1k_input"]
                + (output_tokens / 1000.0) * profile["wh_per_1k_output"],
                4,
            )
            energy_kwh = round(energy_wh / 1000.0, 7)
            measurement_type = "estimated" if is_live_api else "simulated_demo"
            uncertainty_pct = profile["uncertainty_pct"]
            methodology = (
                "Token-weighted inference model (prefill + decode Wh/1k tokens * PUE) "
                "using documented academic/IEA benchmarks. "
                + ("Live provider token counts." if is_live_api else "Simulated demo token counts (no live API key).")
            )

        baseline_energy_wh = round(
            (input_tokens / 1000.0) * baseline_profile["wh_per_1k_input"]
            + (output_tokens / 1000.0) * baseline_profile["wh_per_1k_output"],
            4,
        )
        if tier == "advanced":
            baseline_energy_wh = max(baseline_energy_wh, energy_wh)

        energy_saved_wh = round(max(0.0, baseline_energy_wh - energy_wh), 4)

        # Documented formula: CO2e (kg) = Energy (kWh) * Carbon intensity (gCO2e/kWh) / 1000
        co2_kg = round((energy_kwh * grid_carbon_intensity) / 1000.0, 7)
        baseline_co2_kg = round(((baseline_energy_wh / 1000.0) * grid_carbon_intensity) / 1000.0, 7)
        co2_saved_kg = round(max(0.0, baseline_co2_kg - co2_kg), 7)

        est_cost = round(
            (input_tokens / 1_000_000.0) * profile["usd_per_1m_input"]
            + (output_tokens / 1_000_000.0) * profile["usd_per_1m_output"],
            6,
        )
        base_cost = round(
            (input_tokens / 1_000_000.0) * baseline_profile["usd_per_1m_input"]
            + (output_tokens / 1_000_000.0) * baseline_profile["usd_per_1m_output"],
            6,
        )
        if tier == "advanced":
            base_cost = max(base_cost, est_cost)
        cost_saved = round(max(0.0, base_cost - est_cost), 6)

        return EnergyMeasurementRecord(
            provider=provider if is_live_api else f"{provider} (simulated_demo)",
            model_id=model_id,
            model_version=profile["version"],
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            hardware_info=profile["hardware"],
            request_duration_ms=round(request_duration_ms, 2),
            energy_wh=energy_wh,
            energy_kwh=energy_kwh,
            baseline_energy_wh=baseline_energy_wh,
            energy_saved_wh=energy_saved_wh,
            region_id=region_id,
            grid_carbon_intensity_gco2_kwh=grid_carbon_intensity,
            co2_kg=co2_kg,
            baseline_co2_kg=baseline_co2_kg,
            co2_saved_kg=co2_saved_kg,
            estimated_cost_usd=est_cost,
            baseline_cost_usd=base_cost,
            cost_saved_usd=cost_saved,
            measurement_type=measurement_type,
            methodology=methodology,
            uncertainty_pct=uncertainty_pct,
        )


class CodeCarbonAdapter(TokenBasedEnergyAdapter):
    """Adapter ready for direct CodeCarbon / hardware RAPL telemetry when running self-hosted models."""

    def measure_with_codecarbon_if_available(self, **kwargs) -> EnergyMeasurementRecord:
        # In cloud-hosted API mode, direct hardware RAPL is unavailable; delegate to token estimator.
        # Self-hosted GPU deployments can pass `telemetry_kwh` from CodeCarbon EmissionsTracker.
        return self.measure(**kwargs)


energy_meter = CodeCarbonAdapter()
