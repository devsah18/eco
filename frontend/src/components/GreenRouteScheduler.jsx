import { useEffect, useState } from 'react';
import {
  Globe2,
  Clock,
  Zap,
  Leaf,
  Server,
  CalendarCheck,
  CheckCircle2,
  AlertCircle,
  Shield,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { api } from '../api/client';

const WORKLOAD_TYPES = ['Model Training', 'Batch Inference', 'Vector Embeddings', 'ETL & Data Prep'];

export default function GreenRouteScheduler({ onTelemetryUpdate }) {
  const [regions, setRegions] = useState([]);
  const [selectedRegionId, setSelectedRegionId] = useState('eu-north-1');
  const [jobName, setJobName] = useState('Nightly LLM Fine-Tuning');
  const [workloadType, setWorkloadType] = useState('Model Training');
  const [preferredRegion, setPreferredRegion] = useState('us-east-1');
  const [dataResidency, setDataResidency] = useState('any');
  const [priority, setPriority] = useState('carbon');
  const [kwhDemand, setKwhDemand] = useState(250);
  const [maxDelayHours, setMaxDelayHours] = useState(12);
  const [maxLatencyMs, setMaxLatencyMs] = useState(100);
  const [allowRegionShift, setAllowRegionShift] = useState(true);
  const [preview, setPreview] = useState(null);
  const [scheduledToast, setScheduledToast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getRegions()
      .then((res) => setRegions(res.regions || []))
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setError('');
      api
        .previewGreenRoute({
          kwh_demand: Number(kwhDemand),
          max_delay_hours: Number(maxDelayHours),
          allow_region_shift: allowRegionShift,
          preferred_region: preferredRegion,
          max_latency_ms: Number(maxLatencyMs),
          data_residency: dataResidency,
          priority,
        })
        .then((res) => {
          setPreview(res);
          if (res?.optimal?.region_id) {
            setSelectedRegionId(res.optimal.region_id);
          }
        })
        .catch((err) => {
          setPreview(null);
          setError(err.message || 'No regions match the selected constraints.');
        });
    }, 150);
    return () => clearTimeout(timer);
  }, [kwhDemand, maxDelayHours, allowRegionShift, preferredRegion, maxLatencyMs, dataResidency, priority]);

  const handleSchedule = async (e) => {
    e.preventDefault();
    if (!jobName.trim()) return;
    setLoading(true);
    setError('');
    setScheduledToast(null);
    try {
      const res = await api.scheduleGreenRoute({
        job_name: jobName.trim(),
        workload_type: workloadType,
        kwh_demand: Number(kwhDemand),
        max_delay_hours: Number(maxDelayHours),
        allow_region_shift: allowRegionShift,
        preferred_region: preferredRegion,
        max_latency_ms: Number(maxLatencyMs),
        data_residency: dataResidency,
        priority,
      });
      setScheduledToast(res.job);
      if (onTelemetryUpdate) onTelemetryUpdate();
    } catch (err) {
      setError(err.message || 'Failed to record recommendation');
    } finally {
      setLoading(false);
    }
  };

  const activeRegion = regions.find((r) => r.id === selectedRegionId) || regions[0];

  return (
    <div className="space-y-6 pb-12">
      <div>
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-sky-400">
          <Globe2 className="h-4 w-4" />
          Module 02 · GreenRoute Carbon-Aware Scheduler
        </div>
        <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
          Constraint-Aware Clean Grid Recommendations
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          Enforces data residency, latency SLAs, and priority rules using live Electricity Maps / WattTime feeds (or
          explicitly labeled demo baselines when unconfigured).
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Scheduler Form */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-5">
          <form onSubmit={handleSchedule} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                Workload Name
              </label>
              <input
                type="text"
                value={jobName}
                onChange={(e) => setJobName(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Workload Type
                </label>
                <select
                  value={workloadType}
                  onChange={(e) => setWorkloadType(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                >
                  {WORKLOAD_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Priority
                </label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                >
                  <option value="carbon">Lowest Carbon (gCO₂e)</option>
                  <option value="balanced">Balanced (Carbon + Cost)</option>
                  <option value="cost">Lowest Cost ($)</option>
                  <option value="urgent">Urgent (Zero Delay)</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Data Residency
                </label>
                <select
                  value={dataResidency}
                  onChange={(e) => setDataResidency(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                >
                  <option value="any">Global (Any)</option>
                  <option value="EU">EU / UK Only</option>
                  <option value="US">US Only</option>
                  <option value="CA">Canada Only</option>
                  <option value="APAC">APAC Only</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Baseline Region
                </label>
                <select
                  value={preferredRegion}
                  onChange={(e) => setPreferredRegion(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                >
                  {regions.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.id}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs">
                <span className="font-semibold uppercase tracking-wider text-slate-400">Energy Demand</span>
                <span className="font-mono font-bold text-emerald-400">{kwhDemand} kWh</span>
              </div>
              <input
                type="range"
                min={20}
                max={1500}
                step={10}
                value={kwhDemand}
                onChange={(e) => setKwhDemand(Number(e.target.value))}
                className="mt-1.5 w-full accent-emerald-400"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="flex justify-between text-[11px]">
                  <span className="font-semibold text-slate-400">Max Delay</span>
                  <span className="font-mono font-bold text-sky-400">{maxDelayHours}h</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={23}
                  value={maxDelayHours}
                  onChange={(e) => setMaxDelayHours(Number(e.target.value))}
                  className="mt-1.5 w-full accent-sky-400"
                />
              </div>
              <div>
                <div className="flex justify-between text-[11px]">
                  <span className="font-semibold text-slate-400">Max Latency</span>
                  <span className="font-mono font-bold text-violet-300">{maxLatencyMs} ms</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={100}
                  step={5}
                  value={maxLatencyMs}
                  onChange={(e) => setMaxLatencyMs(Number(e.target.value))}
                  className="mt-1.5 w-full accent-violet-400"
                />
              </div>
            </div>

            <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2.5">
              <span className="text-xs font-medium text-slate-200">Allow Cross-Region Green Shift</span>
              <input
                type="checkbox"
                checked={allowRegionShift}
                onChange={(e) => setAllowRegionShift(e.target.checked)}
                className="h-4 w-4 accent-emerald-500"
              />
            </label>

            {preview && (
              <div className="glass-card-emerald rounded-xl p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                    Recommended Target
                  </span>
                  <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-xs font-bold text-emerald-300">
                    -{preview.reduction_pct}% CO₂
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <p className="text-slate-400">Region ({preview.optimal.residency})</p>
                    <p className="mt-0.5 font-semibold text-white">{preview.optimal.region_name}</p>
                    <p className="text-[11px] text-emerald-400">{preview.optimal.latency_ms} ms latency</p>
                  </div>
                  <div>
                    <p className="text-slate-400">Window</p>
                    <p className="mt-0.5 font-mono font-semibold text-white">{preview.optimal.scheduled_time}</p>
                    <p className="text-[11px] text-sky-300">{preview.optimal.carbon_intensity} gCO₂e/kWh</p>
                  </div>
                </div>
                <div className="flex items-center justify-between border-t border-emerald-500/20 pt-2 text-[11px] text-slate-300">
                  <span>Source: {preview.optimal.data_source}</span>
                  <span className="font-mono font-bold text-emerald-300">-{preview.co2_saved_kg} kg CO₂e</span>
                </div>
                <div className="flex items-start gap-1.5 rounded-lg bg-slate-950/70 p-2 text-[10px] text-slate-400">
                  <Shield className="mt-0.5 h-3 w-3 shrink-0 text-sky-400" />
                  <span>{preview.execution_notice}</span>
                </div>
              </div>
            )}

            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                <AlertCircle className="h-4 w-4 shrink-0" />
                {error}
              </div>
            )}

            {scheduledToast && (
              <div className="flex items-start gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <div>
                  Recommendation saved for <strong>{scheduledToast.job_name}</strong> →{' '}
                  <strong>{scheduledToast.region_name}</strong> at{' '}
                  <span className="font-mono">{scheduledToast.scheduled_time}</span>.
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !preview}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-400 to-emerald-400 px-5 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110 disabled:opacity-50"
            >
              <CalendarCheck className="h-4 w-4" />
              {loading ? 'Saving Recommendation...' : 'Save Scheduling Recommendation'}
            </button>
          </form>
        </div>

        {/* Right: 24h Forecast + Region Table */}
        <div className="space-y-6 lg:col-span-7">
          <div className="glass-card rounded-2xl p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-white">24-Hour Grid Carbon Intensity Forecast</h3>
                <p className="text-xs text-slate-400">
                  {activeRegion
                    ? `${activeRegion.name} · ${activeRegion.data_source}`
                    : 'Loading grid telemetry...'}
                </p>
              </div>
              <div className="text-right text-[11px] text-slate-400">
                <div className="flex items-center justify-end gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-emerald-400" />
                  Best: <span className="font-mono font-semibold text-emerald-300">{activeRegion?.best_window || '--'}</span>
                </div>
                {activeRegion?.last_updated && (
                  <div className="text-[10px] text-slate-500">
                    Updated: {new Date(activeRegion.last_updated).toLocaleTimeString()} (
                    {activeRegion.freshness_seconds ?? 0}s ago · {activeRegion.data_mode})
                  </div>
                )}
              </div>
            </div>

            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={activeRegion?.forecast_24h || []}>
                  <defs>
                    <linearGradient id="carbonGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.45} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="label" stroke="#64748b" tick={{ fontSize: 11 }} interval={3} />
                  <YAxis stroke="#64748b" tick={{ fontSize: 11 }} unit=" g" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '12px',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="carbon_intensity"
                    name="Carbon Intensity (gCO₂e/kWh)"
                    stroke="#10b981"
                    strokeWidth={2.5}
                    fill="url(#carbonGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-6">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-sky-400" />
                <h3 className="text-base font-bold text-white">Regional Grid Telemetry</h3>
              </div>
              <span className="text-xs text-slate-400">Click any row to inspect forecast</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="pb-2.5 font-semibold">Region</th>
                    <th className="pb-2.5 font-semibold">Residency</th>
                    <th className="pb-2.5 font-semibold">Renewable</th>
                    <th className="pb-2.5 font-semibold">Carbon</th>
                    <th className="pb-2.5 font-semibold">Latency / PUE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {regions.map((r) => {
                    const isSelected = r.id === selectedRegionId;
                    return (
                      <tr
                        key={r.id}
                        onClick={() => setSelectedRegionId(r.id)}
                        className={`cursor-pointer transition ${
                          isSelected ? 'bg-emerald-500/10' : 'hover:bg-slate-800/40'
                        }`}
                      >
                        <td className="py-3 pr-2">
                          <div className="font-semibold text-white">{r.name}</div>
                          <div className="font-mono text-[11px] text-slate-500">{r.id}</div>
                        </td>
                        <td className="py-3 pr-2 font-mono text-slate-300">{r.residency}</td>
                        <td className="py-3 pr-2">
                          {r.renewable_pct !== null && r.renewable_pct !== undefined ? (
                            <span className="inline-flex items-center gap-1 font-mono font-semibold text-emerald-400">
                              <Leaf className="h-3 w-3" />
                              {r.renewable_pct}%
                            </span>
                          ) : (
                            <span className="text-slate-500">N/A</span>
                          )}
                        </td>
                        <td className="py-3 pr-2 font-mono">
                          <span
                            className={
                              r.carbon_intensity < 100
                                ? 'text-emerald-400'
                                : r.carbon_intensity < 250
                                ? 'text-amber-300'
                                : 'text-rose-400'
                            }
                          >
                            {r.carbon_intensity} gCO₂e
                          </span>
                        </td>
                        <td className="py-3 font-mono text-slate-300">
                          <span className="inline-flex items-center gap-1">
                            <Zap className="h-3 w-3 text-sky-400" />
                            {r.latency_ms}ms · {r.pue}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {preview?.regional_comparison && (
            <div className="glass-card rounded-2xl p-6">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-white">Constraint-Filtered Regional Comparison</h3>
                  <p className="text-xs text-slate-400">
                    Evaluates all regions against residency ({preview.constraints_applied.data_residency}), latency (≤
                    {preview.constraints_applied.max_latency_ms}ms), and delay (≤
                    {preview.constraints_applied.max_delay_hours}h) restrictions.
                  </p>
                </div>
                <span className="rounded-full bg-sky-500/15 px-2.5 py-1 text-[11px] font-semibold text-sky-300">
                  Recommendation Only · Not Cloud Executed
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="pb-2 font-semibold">Region</th>
                      <th className="pb-2 font-semibold">Best Window</th>
                      <th className="pb-2 font-semibold">Est. CO₂e</th>
                      <th className="pb-2 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {preview.regional_comparison.map((rc) => (
                      <tr key={rc.region_id} className={rc.eligible ? '' : 'opacity-50'}>
                        <td className="py-2.5 pr-2">
                          <span className="font-semibold text-white">{rc.region_name}</span>{' '}
                          <span className="font-mono text-[10px] text-slate-500">({rc.residency})</span>
                        </td>
                        <td className="py-2.5 pr-2 font-mono text-slate-300">
                          {rc.best_window} ({rc.best_window_intensity} g)
                        </td>
                        <td className="py-2.5 pr-2 font-mono font-semibold text-emerald-300">{rc.co2_kg} kg</td>
                        <td className="py-2.5 text-[11px]">
                          {rc.eligible ? (
                            <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-emerald-300">Eligible</span>
                          ) : (
                            <span className="rounded bg-rose-500/15 px-2 py-0.5 text-rose-300">
                              {rc.exclusion_reason}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
