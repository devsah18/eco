import {
  Zap,
  Leaf,
  DollarSign,
  Cpu,
  BarChart3,
  TreePine,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';

export default function ImpactDashboard({ data, onRefresh }) {
  if (!data) {
    return (
      <div className="glass-card rounded-2xl p-12 text-center text-slate-400">
        Loading organization sustainability telemetry...
      </div>
    );
  }

  const {
    kpis,
    measurement_breakdown,
    model_split,
    trend_series,
    region_breakdown,
    recent_prompts,
    recent_jobs,
    activity_logs,
  } = data;

  const cards = [
    {
      label: 'Total Electricity Saved',
      value: `${kpis.total_energy_saved_kwh.toLocaleString()} kWh`,
      sub: 'EcoPrompt + GreenRoute PUE',
      icon: Zap,
      color: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20',
    },
    {
      label: 'Carbon Emissions Avoided',
      value: `${kpis.total_co2_saved_kg.toLocaleString()} kg CO₂e`,
      sub: `≈ ${kpis.trees_equivalent} mature trees / yr`,
      icon: Leaf,
      color: 'text-sky-400',
      bg: 'bg-sky-500/10 border-sky-500/20',
    },
    {
      label: 'Cloud Compute Cost Saved',
      value: `$${kpis.total_cost_saved_usd.toLocaleString()}`,
      sub: `${kpis.scheduled_jobs_count} recommendations saved`,
      icon: DollarSign,
      color: 'text-amber-300',
      bg: 'bg-amber-500/10 border-amber-500/20',
    },
    {
      label: 'Lightweight Route Rate',
      value: `${kpis.eco_route_rate_pct}%`,
      sub: `${kpis.total_prompts_routed.toLocaleString()} total prompts`,
      icon: Cpu,
      color: 'text-violet-300',
      bg: 'bg-violet-500/10 border-violet-500/20',
    },
  ];

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-400">
            <BarChart3 className="h-4 w-4" />
            Module 03 · Organization Sustainability Analytics
          </div>
          <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Defensible Energy &amp; Carbon Telemetry
          </h2>
        </div>

        <button
          onClick={onRefresh}
          className="inline-flex items-center gap-2 self-start rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40"
        >
          <RefreshCw className="h-3.5 w-3.5 text-emerald-400" />
          Refresh Telemetry
        </button>
      </div>

      {/* Data Transparency Banner */}
      {measurement_breakdown && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl px-5 py-3.5 text-xs">
          <div className="flex items-center gap-2 text-slate-300">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <span>
              <strong>Measurement Classification:</strong> Distinguishes directly measured telemetry from token-based
              estimates and simulated demo baselines.
            </span>
          </div>
          <div className="flex flex-wrap gap-2 font-mono">
            <span className="rounded-lg bg-emerald-500/15 px-2.5 py-1 text-emerald-300">
              Measured: {measurement_breakdown.measured}
            </span>
            <span className="rounded-lg bg-sky-500/15 px-2.5 py-1 text-sky-300">
              Estimated: {measurement_breakdown.estimated}
            </span>
            <span className="rounded-lg bg-amber-500/15 px-2.5 py-1 text-amber-300">
              Simulated Demo: {measurement_breakdown.simulated_demo}
            </span>
          </div>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map(({ label, value, sub, icon: Icon, color, bg }) => (
          <div key={label} className="glass-card rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">{label}</span>
              <div className={`flex h-9 w-9 items-center justify-center rounded-xl border ${bg} ${color}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <p className={`mt-3 font-mono text-2xl font-bold ${color}`}>{value}</p>
            <p className="mt-1 flex items-center gap-1 text-xs text-slate-400">
              {label.includes('Carbon') && <TreePine className="h-3.5 w-3.5 text-emerald-400" />}
              {sub}
            </p>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-6 lg:col-span-8">
          <h3 className="text-base font-bold text-white">Organization Energy (kWh) &amp; Carbon (kg CO₂e) Saved</h3>
          <p className="mb-4 text-xs text-slate-400">
            CO₂e (kg) = Energy (kWh) × Grid Carbon Intensity (gCO₂e/kWh) ÷ 1000
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend_series}>
                <defs>
                  <linearGradient id="energyFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="co2Fill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#38bdf8" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#38bdf8" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="day" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} />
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
                  dataKey="energy_saved_kwh"
                  name="Electricity Saved (kWh)"
                  stroke="#10b981"
                  strokeWidth={2.5}
                  fill="url(#energyFill)"
                />
                <Area
                  type="monotone"
                  dataKey="co2_saved_kg"
                  name="CO₂ Avoided (kg)"
                  stroke="#38bdf8"
                  strokeWidth={2.5}
                  fill="url(#co2Fill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card flex flex-col justify-between rounded-2xl p-6 lg:col-span-4">
          <div>
            <h3 className="text-base font-bold text-white">EcoPrompt Routing Split</h3>
            <p className="text-xs text-slate-400">Lightweight vs Advanced Tier</p>
          </div>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={model_split}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={76}
                  paddingAngle={4}
                >
                  {model_split.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-2 border-t border-slate-800 pt-3">
            {model_split.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  {item.name}
                </div>
                <span className="font-mono font-bold text-white">{item.value.toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Regional Breakdown + Audit Logs */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-6 lg:col-span-5">
          <h3 className="text-base font-bold text-white">CO₂ Avoided by Clean Region</h3>
          <p className="mb-4 text-xs text-slate-400">GreenRoute recommendations (kg CO₂e)</p>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={region_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="region" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="co2_saved_kg" name="CO₂ Saved (kg)" fill="#10b981" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6 lg:col-span-7">
          <h3 className="mb-4 text-base font-bold text-white">Recent Organization Telemetry &amp; Audit Trail</h3>
          <div className="space-y-2.5">
            {recent_jobs.slice(0, 2).map((j) => (
              <div
                key={j.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2.5 text-xs"
              >
                <div>
                  <span className="mr-2 rounded bg-sky-500/15 px-2 py-0.5 font-semibold text-sky-300">
                    GreenRoute ({j.data_mode})
                  </span>
                  <span className="font-semibold text-white">{j.job_name}</span>
                  <span className="ml-2 text-slate-400">→ {j.region_name}</span>
                </div>
                <span className="font-mono font-bold text-emerald-400">-{j.co2_saved_kg} kg CO₂e</span>
              </div>
            ))}

            {recent_prompts.slice(0, 3).map((p) => (
              <div
                key={p.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2.5 text-xs"
              >
                <div className="max-w-md truncate">
                  <span className="mr-2 rounded bg-emerald-500/15 px-2 py-0.5 font-semibold text-emerald-300">
                    {p.model_id} · {p.measurement_type}
                  </span>
                  <span className="text-slate-300">{p.prompt_preview}</span>
                </div>
                <span className="font-mono font-bold text-emerald-400">
                  {p.energy_saved_wh > 0 ? `-${p.energy_saved_wh} Wh` : `${p.energy_wh} Wh`}
                </span>
              </div>
            ))}

            {activity_logs && activity_logs.slice(0, 2).map((log) => (
              <div
                key={log.id}
                className="flex items-center justify-between rounded-xl border border-slate-800/60 bg-slate-950/40 px-4 py-2 text-[11px] text-slate-400"
              >
                <span>
                  Audit: <strong className="text-slate-200">{log.action}</strong> ({log.resource_type})
                </span>
                <span className="font-mono">{new Date(log.created_at).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
