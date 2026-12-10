import { useState } from 'react';
import {
  Cpu,
  Send,
  Zap,
  Leaf,
  DollarSign,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Layers,
  Clock,
  ArrowUpRight,
  Info,
} from 'lucide-react';
import { api } from '../api/client';
import { computeBeforeAfterComparison } from '../utils/carbonEngine';

const SAMPLE_PROMPTS = [
  {
    label: 'Simple · What is AI?',
    text: 'What is Artificial Intelligence? Explain its main types briefly.',
  },
  {
    label: 'Simple · GHG Summary',
    text: 'Summarize GHG Protocol Scope 3 emissions in 3 short bullet points.',
  },
  {
    label: 'Complex · Microservice Architecture',
    text: 'Design a distributed Kubernetes microservice architecture with Kafka, Python FastAPI, and fault-tolerant observability.',
  },
  {
    label: 'Complex · Algorithm & Code',
    text: 'Write a Python dynamic programming algorithm to optimize GPU batch scheduling across multi-region data centers.',
  },
];

export default function EcoPromptStudio({ onTelemetryUpdate, healthInfo, onOpenSettings }) {
  const [prompt, setPrompt] = useState(SAMPLE_PROMPTS[0].text);
  const [regionId, setRegionId] = useState('us-east-1');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const anyLiveProvider =
    healthInfo?.ai_providers?.openai || healthInfo?.ai_providers?.gemini;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    setLoading(true);
    setError('');
    try {
      const data = await api.runEcoPrompt({
        prompt: prompt.trim(),
        region_id: regionId,
      });
      setResult(data);
      if (onTelemetryUpdate) onTelemetryUpdate();
    } catch (err) {
      setError(err.message || 'Failed to route prompt.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-400">
            <Cpu className="h-4 w-4" />
            Module 01 · EcoPrompt Smart AI Router
          </div>
          <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Multi-Factor Prompt Routing &amp; Energy Telemetry
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Evaluates length, reasoning, coding, math, context, and quality expectations using backend-managed AI credentials.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold ${
              anyLiveProvider
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${anyLiveProvider ? 'bg-emerald-400' : 'bg-amber-400'}`} />
            {anyLiveProvider ? 'Live AI Provider Connected' : 'Simulated Demo Mode (No Backend Key)'}
          </span>
          {onOpenSettings && (
            <button
              type="button"
              onClick={onOpenSettings}
              className="rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40"
            >
              Routing Rules
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Prompt Input */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="flex items-center justify-between">
              <label className="text-sm font-semibold text-white">Ask EcoPrompt</label>
              <span className="text-xs text-slate-400">
                {prompt.trim().split(/\s+/).filter(Boolean).length} words
              </span>
            </div>

            <textarea
              rows={5}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Enter a simple factual query or a complex engineering/math prompt..."
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/90 p-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none"
            />

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                Inference Grid Region (for Carbon Accounting)
              </label>
              <select
                value={regionId}
                onChange={(e) => setRegionId(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-emerald-500 focus:outline-none"
              >
                <option value="us-east-1">us-east-1 · Virginia, USA</option>
                <option value="us-west-2">us-west-2 · Oregon, USA</option>
                <option value="eu-north-1">eu-north-1 · Stockholm, Sweden</option>
                <option value="ca-central-1">ca-central-1 · Montreal, Canada</option>
                <option value="eu-west-2">eu-west-2 · London, UK</option>
              </select>
            </div>

            <div className="space-y-2">
              <p className="text-xs font-medium text-slate-400">Quick Test Prompts:</p>
              <div className="flex flex-wrap gap-2">
                {SAMPLE_PROMPTS.map((item) => (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => setPrompt(item.text)}
                    className="rounded-lg border border-slate-700/80 bg-slate-900/80 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-emerald-500/40 hover:text-emerald-300"
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>

            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                <AlertCircle className="h-4 w-4 shrink-0" />
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !prompt.trim()}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {loading ? 'Analyzing Complexity & Executing...' : 'Route & Execute Prompt'}
            </button>
          </form>
        </div>

        {/* Right: Routing Decision & Output */}
        <div className="space-y-6 lg:col-span-6">
          {!result ? (
            <div className="glass-card flex h-full min-h-[340px] flex-col items-center justify-center rounded-2xl p-8 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/30">
                <Sparkles className="h-7 w-7" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-white">Ready for Intelligent Routing</h3>
              <p className="mt-2 max-w-sm text-sm text-slate-400">
                Submit a prompt to inspect the 6-factor complexity score, selected model &amp; provider, token usage,
                latency, and defensible energy/CO₂ methodology.
              </p>
            </div>
          ) : (
            <>
              <div
                className={`rounded-2xl p-6 ${
                  result.execution.tier === 'small'
                    ? 'glass-card-emerald'
                    : result.execution.tier === 'medium'
                    ? 'glass-card border-sky-500/30'
                    : 'glass-card border-violet-500/30'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      {result.execution.provider} · Classifier: {result.routing.classifier_source}
                    </span>
                    <h3 className="mt-0.5 text-xl font-bold text-white">
                      {result.execution.model_id}{' '}
                      <span className="text-xs font-normal text-slate-400">
                        ({result.execution.model_version})
                      </span>
                    </h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {result.execution.escalated && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/20 px-2.5 py-1 text-[11px] font-semibold text-amber-300">
                        <ArrowUpRight className="h-3 w-3" />
                        Quality Escalated
                      </span>
                    )}
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wider ${
                        result.execution.tier === 'small'
                          ? 'bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40'
                          : result.execution.tier === 'medium'
                          ? 'bg-sky-500/20 text-sky-300 ring-1 ring-sky-500/40'
                          : 'bg-violet-500/20 text-violet-300 ring-1 ring-violet-500/40'
                      }`}
                    >
                      {result.execution.tier} Tier
                    </span>
                  </div>
                </div>

                {/* Before vs After Comparison (JS Carbon Engine) */}
                {(() => {
                  const cmp = computeBeforeAfterComparison({
                    beforeEnergyWh: result.energy.baseline_energy_wh,
                    afterEnergyWh: result.energy.energy_wh,
                    carbonIntensityGco2PerKwh: result.energy.grid_carbon_intensity_gco2_kwh,
                  });
                  return (
                    <div className="mt-4 grid grid-cols-3 gap-2.5 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-center">
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                          Before (Large Model)
                        </p>
                        <p className="mt-0.5 font-mono text-sm font-bold text-rose-300">
                          {cmp.beforeCo2Grams} gCO₂e
                        </p>
                        <p className="text-[10px] text-slate-500">{result.energy.baseline_energy_wh} Wh</p>
                      </div>
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                          After (Routed)
                        </p>
                        <p className="mt-0.5 font-mono text-sm font-bold text-emerald-300">
                          {cmp.afterCo2Grams} gCO₂e
                        </p>
                        <p className="text-[10px] text-slate-500">{result.energy.energy_wh} Wh</p>
                      </div>
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                          Savings
                        </p>
                        <p className="mt-0.5 font-mono text-sm font-bold text-sky-300">
                          -{cmp.reductionPct}%
                        </p>
                        <p className="text-[10px] text-slate-500">{cmp.savedCo2Grams} gCO₂e</p>
                      </div>
                    </div>
                  );
                })()}

                {/* Complexity Score */}
                <div className="mt-4 space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-400">
                      Complexity Score (Threshold {Math.round(result.routing.threshold * 100)})
                    </span>
                    <span className="font-mono font-semibold text-white">
                      {Math.round(result.routing.complexity_score * 100)} / 100 · Conf{' '}
                      {Math.round(result.routing.confidence * 100)}%
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full rounded-full transition-all ${
                        result.execution.tier === 'small'
                          ? 'bg-emerald-400'
                          : result.execution.tier === 'medium'
                          ? 'bg-sky-400'
                          : 'bg-violet-400'
                      }`}
                      style={{ width: `${Math.round(result.routing.complexity_score * 100)}%` }}
                    />
                  </div>
                </div>

                {/* Explanation chips */}
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {result.routing.explanation.map((r) => (
                    <span
                      key={r}
                      className="inline-flex items-center gap-1 rounded-lg bg-slate-900/80 px-2.5 py-1 text-[11px] text-slate-300"
                    >
                      <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                      {r}
                    </span>
                  ))}
                </div>

                {/* Metrics Grid */}
                <div className="mt-5 grid grid-cols-2 gap-3 border-t border-slate-800/80 pt-4 sm:grid-cols-4">
                  <div className="rounded-xl bg-slate-950/60 p-3">
                    <div className="flex items-center gap-1 text-[11px] text-slate-400">
                      <Zap className="h-3 w-3 text-emerald-400" />
                      Energy Saved
                    </div>
                    <p className="mt-1 font-mono text-sm font-bold text-emerald-400">
                      {result.energy.energy_saved_wh} Wh
                    </p>
                    <p className="text-[10px] text-slate-500">Used {result.energy.energy_wh} Wh</p>
                  </div>

                  <div className="rounded-xl bg-slate-950/60 p-3">
                    <div className="flex items-center gap-1 text-[11px] text-slate-400">
                      <Leaf className="h-3 w-3 text-sky-400" />
                      CO₂ Avoided
                    </div>
                    <p className="mt-1 font-mono text-sm font-bold text-sky-400">
                      {(result.energy.co2_saved_kg * 1000).toFixed(3)} g
                    </p>
                    <p className="text-[10px] text-slate-500">±{result.energy.uncertainty_pct}% uncert.</p>
                  </div>

                  <div className="rounded-xl bg-slate-950/60 p-3">
                    <div className="flex items-center gap-1 text-[11px] text-slate-400">
                      <Clock className="h-3 w-3 text-violet-300" />
                      Latency &amp; Tokens
                    </div>
                    <p className="mt-1 font-mono text-sm font-bold text-white">
                      {result.execution.latency_ms} ms
                    </p>
                    <p className="text-[10px] text-slate-500">
                      {result.execution.input_tokens} in / {result.execution.output_tokens} out
                    </p>
                  </div>

                  <div className="rounded-xl bg-slate-950/60 p-3">
                    <div className="flex items-center gap-1 text-[11px] text-slate-400">
                      <DollarSign className="h-3 w-3 text-amber-300" />
                      Est. Cost Saved
                    </div>
                    <p className="mt-1 font-mono text-sm font-bold text-amber-300">
                      ${result.energy.cost_saved_usd}
                    </p>
                    <p className="text-[10px] text-slate-500">Est. ${result.energy.estimated_cost_usd}</p>
                  </div>
                </div>

                <div className="mt-3 flex items-start gap-2 rounded-xl bg-slate-950/60 p-3 text-[11px] text-slate-400">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  <div className="space-y-1">
                    <div>
                      <strong className="uppercase text-slate-200">{result.energy.measurement_type}</strong> ·{' '}
                      {result.energy.methodology}
                    </div>
                    <div className="font-mono text-[10px] text-slate-500">
                      Inference: {result.energy.inference_energy_wh} Wh · Classifier:{' '}
                      {result.energy.classifier_energy_wh || 0} Wh · Escalation Overhead:{' '}
                      {result.energy.escalation_energy_wh || 0} Wh
                    </div>
                    {result.energy.exact_measurement_disclaimer && (
                      <div className="text-[10px] text-amber-300/80">{result.energy.exact_measurement_disclaimer}</div>
                    )}
                  </div>
                </div>
              </div>

              {/* Model Output */}
              <div className="glass-card rounded-2xl p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    <Layers className="h-4 w-4 text-emerald-400" />
                    Model Output
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      result.execution.is_live_api
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : 'bg-amber-500/20 text-amber-300'
                    }`}
                  >
                    {result.execution.is_live_api
                      ? 'Live Provider Response'
                      : 'Simulated Demo Response (Not Live AI)'}
                  </span>
                </div>
                <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">
                  {result.answer}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
