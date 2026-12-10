from typing import Dict, Any, Optional
from energy_meter import EnergyMeasurementRecord, get_model_profile


def build_counterfactual_comparison(
    *,
    energy_rec: EnergyMeasurementRecord,
    baseline_model_id: str,
    routed_tier: str,
    escalated: bool,
    classifier_model: str,
) -> Dict[str, Any]:
    """
    Counterfactual Baseline Engine (Before vs After Carbon Comparison).

    BEFORE:
      Estimated energy & CO2e if the same workload (same input/output tokens and grid intensity)
      had been handled directly by the configured baseline large model.
    AFTER:
      Estimated (or measured) energy & CO2e using intelligent 3-tier routing,
      explicitly including classifier energy and any quality-escalation overhead.
    SAVINGS:
      Difference between BEFORE and AFTER, using:
        CO2e (kg) = Energy (kWh) * Carbon Intensity (gCO2e/kWh) / 1000
        CO2e Saved = Before CO2e - After CO2e
        Reduction (%) = (CO2e Saved / Before CO2e) * 100
    """
    baseline_profile = get_model_profile(baseline_model_id, tier="large", provider="gemini")
    routed_profile = get_model_profile(energy_rec.model_id, tier=routed_tier, provider=energy_rec.provider)

    before_energy_wh = energy_rec.baseline_energy_wh
    before_energy_kwh = round(before_energy_wh / 1000.0, 7)
    before_co2_kg = energy_rec.baseline_co2_kg
    before_co2_g = round(before_co2_kg * 1000.0, 4)

    after_energy_wh = energy_rec.energy_wh
    after_energy_kwh = energy_rec.energy_kwh
    after_co2_kg = energy_rec.co2_kg
    after_co2_g = round(after_co2_kg * 1000.0, 4)

    co2_saved_kg = round(max(0.0, before_co2_kg - after_co2_kg), 7)
    co2_saved_g = round(max(0.0, before_co2_g - after_co2_g), 4)
    energy_saved_wh = round(max(0.0, before_energy_wh - after_energy_wh), 4)
    reduction_pct = round((co2_saved_kg / before_co2_kg) * 100.0, 2) if before_co2_kg > 0 else 0.0

    return {
        "baseline_model_id": baseline_model_id,
        "routed_model_id": energy_rec.model_id,
        "routed_tier": routed_tier,
        "classifier_model": classifier_model,
        "escalated": escalated,
        "measurement_type": energy_rec.measurement_type,
        "before": {
            "model_id": baseline_model_id,
            "energy_wh": before_energy_wh,
            "energy_kwh": before_energy_kwh,
            "co2_kg": before_co2_kg,
            "co2_g": before_co2_g,
            "cost_usd": energy_rec.baseline_cost_usd,
        },
        "after": {
            "model_id": energy_rec.model_id,
            "inference_energy_wh": energy_rec.inference_energy_wh,
            "classifier_energy_wh": energy_rec.classifier_energy_wh,
            "escalation_energy_wh": energy_rec.escalation_energy_wh,
            "energy_wh": after_energy_wh,
            "energy_kwh": after_energy_kwh,
            "co2_kg": after_co2_kg,
            "co2_g": after_co2_g,
            "cost_usd": energy_rec.estimated_cost_usd,
        },
        "savings": {
            "energy_saved_wh": energy_saved_wh,
            "co2_saved_kg": co2_saved_kg,
            "co2_saved_g": co2_saved_g,
            "cost_saved_usd": energy_rec.cost_saved_usd,
            "reduction_pct": reduction_pct,
        },
        "methodology": (
            "Counterfactual same-workload comparison: Before = baseline large model on identical token counts "
            "and regional grid carbon intensity; After = routed model inference + classifier energy + "
            "escalation overhead. No fixed savings percentages are used."
        ),
        "assumptions": {
            "formula": "CO2e (kg) = Energy (kWh) * Carbon Intensity (gCO2e/kWh) / 1000",
            "grid_carbon_intensity_gco2_kwh": energy_rec.grid_carbon_intensity_gco2_kwh,
            "region_id": energy_rec.region_id,
            "input_tokens": energy_rec.input_tokens,
            "output_tokens": energy_rec.output_tokens,
            "baseline_coefficients": {
                "wh_per_1k_input": baseline_profile["wh_per_1k_input"],
                "wh_per_1k_output": baseline_profile["wh_per_1k_output"],
                "hardware": baseline_profile["hardware"],
                "uncertainty_pct": baseline_profile["uncertainty_pct"],
            },
            "routed_coefficients": {
                "wh_per_1k_input": routed_profile["wh_per_1k_input"],
                "wh_per_1k_output": routed_profile["wh_per_1k_output"],
                "hardware": routed_profile["hardware"],
                "uncertainty_pct": routed_profile["uncertainty_pct"],
            },
        },
    }
