/**
 * GreenCompute Carbon Calculation Engine (JavaScript)
 * Formula: CO2 (g) = Energy (kWh) * Carbon Intensity (gCO2eq/kWh)
 * Separated from AI classification models so environmental accounting is deterministic and auditable.
 */

export function calculateCarbonGrams(energyKwh, carbonIntensityGco2PerKwh) {
  const kwh = Math.max(0, Number(energyKwh) || 0);
  const intensity = Math.max(0, Number(carbonIntensityGco2PerKwh) || 0);
  return Number((kwh * intensity).toFixed(4));
}

export function computeBeforeAfterComparison({
  beforeEnergyWh,
  afterEnergyWh,
  carbonIntensityGco2PerKwh,
}) {
  const beforeKwh = (Number(beforeEnergyWh) || 0) / 1000;
  const afterKwh = (Number(afterEnergyWh) || 0) / 1000;

  const beforeCo2Grams = calculateCarbonGrams(beforeKwh, carbonIntensityGco2PerKwh);
  const afterCo2Grams = calculateCarbonGrams(afterKwh, carbonIntensityGco2PerKwh);
  const savedCo2Grams = Number(Math.max(0, beforeCo2Grams - afterCo2Grams).toFixed(4));
  const savedEnergyWh = Number(Math.max(0, (Number(beforeEnergyWh) || 0) - (Number(afterEnergyWh) || 0)).toFixed(4));
  const reductionPct =
    beforeCo2Grams > 0 ? Number(((savedCo2Grams / beforeCo2Grams) * 100).toFixed(1)) : 0;

  return {
    beforeCo2Grams,
    afterCo2Grams,
    savedCo2Grams,
    savedEnergyWh,
    reductionPct,
  };
}
