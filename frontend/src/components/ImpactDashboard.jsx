import { useState } from 'react';
import {
  Zap,
  Leaf,
  DollarSign,
  Cpu,
  BarChart3,
  TreePine,
  RefreshCw,
  ShieldCheck,
  Download,
  Calendar,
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
  Legend,
} from 'recharts';
import { api } from '../api/client';

const RANGE_OPTIONS = [
  { id: 'today', label: 'Today' },
  { id: '7d', label: 'Last 7 Days' },
  { id: '30d', label: 'Last 30 Days' },
  { id: 'custom', label: 'Custom Range' },
];

export default function ImpactDashboard({ data, dateFilter, onDateFilterChange, onRefresh }) {
  const [exporting, setExporting] = useState(false);
  const [exportToast, setExportToast] = useState('');

  if (!data) {
    return (
      <div className="glass-card rounded-2xl p-12 text-center text-slate-400">
        Loading organization sustainability telemetry...
      </div>
    );
  }

  const {
    kpis,
    before_vs_after,
    measurement_breakdown,
    model_split,
    model_energy_comparison = [],
    trend_series,
    region_breakdown,
    recent_prompts,
    recent_jobs,
    activity_logs,
  } = data;

  const activeRange = dateFilter?.rangePreset || '30d';

  const handleRangeClick = (preset) => {
    if (!onDateFilterChange) return;
    onDateFilterChange({
      rangePreset: preset,
      startDate: dateFilter?.startDate || '',
      endDate: dateFilter?.endDate || '',
    });
  };

  const handleExport = async (format) => {
    setExporting(true);
    setExportToast('');
    try {
      const res = await api.exportReport({
        report_name: `GreenCompute Sustainability Report (${activeRange})`,
        range_preset: activeRange,
        start_date: dateFilter?.startDate || null,
        end_date: dateFilter?.endDate || null,
        export_format: format,
      });

      let blob;
      let filename;
      if (format === 'csv') {
        const rows = [
          ['Metric', 'Value', 'Unit'],
          ['Total Electricity Consumed', kpis.total_electricity_kwh ?? 0, 'kWh'],
          ['Total Electricity Saved', kpis.total_energy_saved_kwh, 'kWh'],
          ['Before Optimization CO2e', before_vs_after?.before_co2_g ?? 0, 'gCO2e'],
          ['After Optimization CO2e', before_vs_after?.after_co2_g ?? 0, 'gCO2e'],
          ['Total CO2e Avoided', kpis.total_co2_saved_kg, 'kgCO2e'],
          ['Emissions Reduction', before_vs_after?.reduction_pct ?? 0, '%'],
          ['Measured Records', measurement_breakdown?.measured ?? 0, 'count'],
          ['Estimated Records', measurement_breakdown?.estimated ?? 0, 'count'],
          ['Simulated Demo Records', measurement_breakdown?.simulated_demo ?? 0, 'count'],
        ];
        const csvText = rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
        blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
        filename = `greencompute-report-${activeRange}.csv`;
      } else {
        blob = new Blob([JSON.stringify(res.report, null, 2)], { type: 'application/json' });
        filename = `greencompute-report-${activeRange}.json`;
      }

      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setExportToast(`Exported ${filename}`);
    } catch (err) {
      setExportToast(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  const beforeAfterChartData = before_vs_after
    ? [
        {
          name: 'Energy (Wh)',
          Before: before_vs_after.before_energy_wh,
          After: before_vs_after.after_energy_wh,
        },
        {
          name: 'Emissions (gCO₂e)',
          Before: before_vs_after.before_co2_g,
          After: before_vs_after.after_co2_g,
        },
      ]
    : [];

  const cards = [
    {
      label: 'Total Electricity Consumed',
      value: `${(kpis.total_electricity_kwh ?? 0).toLocaleString()} kWh`,
      sub: `${kpis.total_prompts_routed.toLocaleString()} prompts routed`,
      icon: Cpu,
      color: 'text-violet-300',
      bg: 'bg-violet-500/10 border-violet-500/20',
    },
    {
      label: 'Total Electricity Saved',
      value: `${kpis.total_energy_saved_kwh.toLocaleString()} kWh`,
      sub: `EcoPrompt + GreenRoute (${kpis.eco_route_rate_pct}% eco-routed)`,
      icon: Zap,
      color: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20',
    },
    {
      label: 'Total CO₂e Avoided',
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
  ];

  return (
    <div className="space-y-6 pb-12">
      {/* Header + Date Filters + Export */}
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-400">
            <BarChart3 className="h-4 w-4" />
            Module 03 · Organization Sustainability Analytics
          </div>
          <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Before vs After Environmental Impact
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1 rounded-xl border border-slate-800 bg-slate-900/80 p-1">
            {RANGE_OPTIONS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => handleRangeClick(opt.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeRange === opt.id
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <button
            type="button"
            disabled={exporting}
            onClick={() => handleExport('csv')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40 disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5 text-sky-400" />
            Export CSV
          </button>

          <button
            type="button"
            disabled={exporting}
            onClick={() => handleExport('json')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40 disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5 text-emerald-400" />
            Export JSON
          </button>

          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40"
          >
            <RefreshCw className="h-3.5 w-3.5 text-emerald-400" />
            Refresh
          </button>
        </div>
      </div>

      {/* Custom Date Range Picker */}
      {activeRange === 'custom' && onDateFilterChange && (
        <div className="glass-card flex flex-wrap items-center gap-3 rounded-2xl p-4 text-xs">
          <Calendar className="h-4 w-4 text-emerald-400" />
          <span className="font-semibold text-slate-300">Custom Range:</span>
          <input
            type="date"
            value={dateFilter?.startDate || ''}
            onChange={(e) =>
              onDateFilterChange({ ...dateFilter, rangePreset: 'custom', startDate: e.target.value })
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200"
          />
          <span className="text-slate-500">to</span>
          <input
            type="date"
            value={dateFilter?.endDate || ''}
            onChange={(e) =>
              onDateFilterChange({ ...dateFilter, rangePreset: 'custom', endDate: e.target.value })
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200"
          />
        </div>
      )}

      {exportToast && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          {exportToast}
        </div>
      )}

      {/* Before vs After Optimization Panel + Dedicated Chart */}
      {before_vs_after && (
        <div className="glass-card-emerald rounded-2xl p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-bold text-white">
                Before vs After Optimization (Counterfactual Baseline Comparison)
              </h3>
              <p className="text-xs text-slate-300">
                Compares running the same workload on the Baseline Large Model (Before) vs. 3-tier Gemini Routing
                including classifier &amp; escalation overhead (After).
              </p>
            </div>
            <span className="rounded-full border border-emerald-500/30 bg-slate-950/70 px-3 py-1 font-mono text-[11px] text-emerald-300">
              CO₂e = Energy (kWh) × Carbon Intensity (gCO₂e/kWh) ÷ 1000
            </span>
          </div>

          <div className="grid gap-4 lg:grid-cols-12">
            <div className="grid gap-4 sm:grid-cols-3 lg:col-span-7">
              <div className="rounded-xl border border-rose-500/20 bg-slate-950/70 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-300">
                  Before Optimization
                </p>
                <p className="mt-1 font-mono text-2xl font-bold text-white">
                  {before_vs_after.before_co2_g} g
                </p>
                <p className="mt-0.5 text-xs text-slate-400">
                  {before_vs_after.before_energy_wh} Wh baseline
                </p>
              </div>

              <div className="rounded-xl border border-emerald-500/30 bg-slate-950/70 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                  After Optimization
                </p>
                <p className="mt-1 font-mono text-2xl font-bold text-emerald-400">
                  {before_vs_after.after_co2_g} g
                </p>
                <p className="mt-0.5 text-xs text-slate-400">
                  {before_vs_after.after_energy_wh} Wh routed
                </p>
                <p className="mt-1 font-mono text-[10px] text-slate-500">
                  Clf: {before_vs_after.classifier_energy_wh ?? 0} Wh · Esc:{' '}
                  {before_vs_after.escalation_energy_wh ?? 0} Wh
                </p>
              </div>

              <div className="rounded-xl border border-sky-500/30 bg-slate-950/70 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-sky-300">
                  Emissions Reduction
                </p>
                <p className="mt-1 font-mono text-2xl font-bold text-sky-400">
                  {before_vs_after.reduction_pct}%
                </p>
                <p className="mt-0.5 text-xs text-slate-400">
                  {before_vs_after.saved_co2_g} g CO₂e avoided
                </p>
              </div>
            </div>

            {/* Dedicated Before vs After Chart */}
            <div className="h-44 rounded-xl border border-slate-800 bg-slate-950/70 p-3 lg:col-span-5">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={beforeAfterChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '12px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Bar dataKey="Before" fill="#fb7185" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="After" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <p className="text-[11px] text-slate-400">
            Note: Results separate measured telemetry from token-weighted estimates and simulated demo records. Token
            counts alone do not provide exact electricity measurements.
          </p>
        </div>
      )}

      {/* Data Transparency Banner */}
      {measurement_breakdown && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl px-5 py-3.5 text-xs">
          <div className="flex items-center gap-2 text-slate-300">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <span>
              <strong>Measurement Classification:</strong> Distinguishes directly measured telemetry from token-based
              estimates and simulated demo records.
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
              {label.includes('CO₂e') && <TreePine className="h-3.5 w-3.5 text-emerald-400" />}
              {sub}
            </p>
          </div>
        ))}
      </div>

      {/* Historical Trends + Model Distribution */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-6 lg:col-span-8">
          <h3 className="text-base font-bold text-white">Historical Sustainability Trends</h3>
          <p className="mb-4 text-xs text-slate-400">
            Daily electricity saved (kWh) &amp; CO₂e avoided (kg)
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
            <h3 className="text-base font-bold text-white">Small / Medium / Large Distribution</h3>
            <p className="text-xs text-slate-400">3-Tier Gemini Routing Split</p>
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

      {/* Model Energy Comparison + Carbon Emissions by Region */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-6 lg:col-span-6">
          <h3 className="text-base font-bold text-white">Model Energy Comparison</h3>
          <p className="mb-4 text-xs text-slate-400">Routed Energy (Wh) vs Baseline Large Model (Wh)</p>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={model_energy_comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="model_id" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="energy_wh" name="Routed Energy (Wh)" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="baseline_energy_wh" name="Baseline Energy (Wh)" fill="#fb7185" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6 lg:col-span-6">
          <h3 className="text-base font-bold text-white">Carbon Emissions &amp; Savings by Region</h3>
          <p className="mb-4 text-xs text-slate-400">CO₂e avoided (kg) &amp; emitted (g) across regions</p>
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
      </div>

      {/* Audit Trail */}
      <div className="glass-card rounded-2xl p-6">
        <h3 className="mb-4 text-base font-bold text-white">Recent Organization Telemetry &amp; Audit Trail</h3>
        <div className="space-y-2.5">
          {recent_jobs.slice(0, 3).map((j) => (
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

          {recent_prompts.slice(0, 4).map((p) => (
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

          {activity_logs && activity_logs.slice(0, 3).map((log) => (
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
  );
}
