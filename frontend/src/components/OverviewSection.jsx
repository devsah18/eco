import { ArrowRight, Cpu, Globe2, BarChart3, Zap, ShieldCheck, CheckCircle2, Sparkles } from 'lucide-react';

export default function OverviewSection({ setActiveTab, kpis }) {
  const pillars = [
    {
      id: 'ecoprompt',
      badge: '01 · Smart AI Routing',
      title: 'EcoPrompt – Smart AI',
      description:
        'Automatically analyzes every user prompt in milliseconds. Simple factual, translation, and summary tasks route to a compact 7B Eco model—reserving 400B+ frontier models only for complex reasoning and code.',
      stat: 'Up to 93% less energy per query',
      icon: Cpu,
      accent: 'from-emerald-400 to-teal-500',
      cta: 'Try EcoPrompt Router',
    },
    {
      id: 'greenroute',
      badge: '02 · Carbon-Aware Scheduling',
      title: 'GreenRoute – Smart Scheduling',
      description:
        'Monitors real-time grid carbon intensity across global cloud regions. Flexible batch jobs, embeddings, and model training automatically shift to hydro, wind, and solar-powered data centers at peak clean windows.',
      stat: 'Up to 95% lower Scope 2/3 CO₂',
      icon: Globe2,
      accent: 'from-sky-400 to-cyan-500',
      cta: 'Open GreenRoute Grid',
    },
    {
      id: 'dashboard',
      badge: '03 · GHG Protocol Telemetry',
      title: 'Dashboard – Live Results',
      description:
        'Tracks electricity saved (kWh), avoided carbon emissions (kg CO₂e), and cloud cost reductions in real time—giving sustainability teams audit-ready Scope 3 & energy efficiency graphs.',
      stat: 'Real-time kWh & CO₂e accounting',
      icon: BarChart3,
      accent: 'from-violet-400 to-emerald-400',
      cta: 'View Impact Dashboard',
    },
  ];

  return (
    <div className="space-y-16 pb-12">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl border border-emerald-500/20 bg-gradient-to-b from-emerald-950/35 via-[#091219] to-[#060b0f] p-8 sm:p-12 lg:p-16">
        <div className="bg-grid-pattern pointer-events-none absolute inset-0 opacity-60" />
        <div className="pointer-events-none absolute -top-24 right-0 h-80 w-80 rounded-full bg-emerald-500/15 blur-3xl" />

        <div className="relative z-10 max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1.5 text-xs font-semibold text-emerald-300">
            <Sparkles className="h-3.5 w-3.5" />
            Next-Gen Sustainable AI Infrastructure
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Cut AI Electricity &amp; Carbon by{' '}
            <span className="bg-gradient-to-r from-emerald-400 via-teal-300 to-sky-400 bg-clip-text text-transparent">
              Up to 85%
            </span>{' '}
            Without Slowing Down.
          </h1>

          <p className="text-base leading-relaxed text-slate-300 sm:text-lg">
            <strong className="text-white">GreenCompute</strong> is the commercial AI optimization platform that
            routes simple prompts to ultra-efficient small models, schedules heavy compute in the cleanest global
            data centers, and measures every kilowatt-hour saved under GHG Protocol standards.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-2">
            <button
              onClick={() => setActiveTab('ecoprompt')}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 px-6 py-3.5 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/25 transition hover:brightness-110"
            >
              Launch EcoPrompt Studio
              <ArrowRight className="h-4 w-4" />
            </button>
            <button
              onClick={() => setActiveTab('greenroute')}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-6 py-3.5 text-sm font-semibold text-slate-200 transition hover:border-emerald-500/40 hover:text-white"
            >
              Schedule Clean Compute
            </button>
            <button
              onClick={() => setActiveTab('dashboard')}
              className="inline-flex items-center gap-2 px-3 py-3 text-sm font-semibold text-emerald-400 transition hover:text-emerald-300"
            >
              View Live Metrics →
            </button>
          </div>
        </div>

        {/* Live Telemetry Strip */}
        <div className="relative z-10 mt-12 grid grid-cols-2 gap-4 border-t border-slate-800/80 pt-8 sm:grid-cols-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Electricity Saved</p>
            <p className="mt-1 font-mono text-2xl font-bold text-emerald-400">
              {kpis ? `${kpis.total_energy_saved_kwh.toLocaleString()} kWh` : '768.0 kWh'}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Carbon Avoided</p>
            <p className="mt-1 font-mono text-2xl font-bold text-sky-400">
              {kpis ? `${kpis.total_co2_saved_kg.toLocaleString()} kg` : '589.1 kg'}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Eco-Route Rate</p>
            <p className="mt-1 font-mono text-2xl font-bold text-white">
              {kpis ? `${kpis.eco_route_rate_pct}%` : '80.5%'}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Cloud Cost Saved</p>
            <p className="mt-1 font-mono text-2xl font-bold text-amber-300">
              {kpis ? `$${kpis.total_cost_saved_usd.toLocaleString()}` : '$189.75'}
            </p>
          </div>
        </div>
      </section>

      {/* 3 Core Pillars */}
      <section className="space-y-6">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-emerald-400">Core Platform</p>
            <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
              Three Intelligent Engines. Zero Wasted Watts.
            </h2>
          </div>
          <p className="text-sm text-slate-400">Click any module below to interact with the live FastAPI backend.</p>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          {pillars.map(({ id, badge, title, description, stat, icon: Icon, accent, cta }) => (
            <div
              key={id}
              className="glass-card group flex flex-col justify-between rounded-2xl p-6 transition duration-300 hover:border-emerald-500/40"
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="rounded-full border border-slate-700/80 bg-slate-800/70 px-3 py-1 text-xs font-medium text-slate-300">
                    {badge}
                  </span>
                  <div className={`flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${accent} text-slate-950`}>
                    <Icon className="h-5 w-5" />
                  </div>
                </div>
                <h3 className="text-xl font-bold text-white">{title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{description}</p>
              </div>

              <div className="mt-6 space-y-4 border-t border-slate-800/80 pt-4">
                <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400">
                  <Zap className="h-3.5 w-3.5" />
                  {stat}
                </div>
                <button
                  onClick={() => setActiveTab(id)}
                  className="flex w-full items-center justify-between rounded-xl border border-slate-700/80 bg-slate-900/70 px-4 py-2.5 text-sm font-semibold text-slate-200 transition group-hover:border-emerald-500/40 group-hover:bg-emerald-500/10 group-hover:text-emerald-300"
                >
                  {cta}
                  <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Enterprise Sustainability & GHG Protocol Section */}
      <section className="glass-card-emerald rounded-2xl p-6 sm:p-8">
        <div className="grid items-center gap-8 lg:grid-cols-2">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-300">
              <ShieldCheck className="h-4 w-4" />
              Enterprise-Ready Sustainability Reporting
            </div>
            <h3 className="text-2xl font-bold text-white">
              Built for Green Data Centers &amp; GHG Protocol Scope 3 Accuracy
            </h3>
            <p className="text-sm leading-relaxed text-slate-300">
              Modern AI workloads consume massive amounts of electricity. GreenCompute bridges AI engineering and
              corporate ESG compliance by combining model-level energy telemetry with location-based and
              market-based grid carbon factors.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {[
              'Smart Small vs. Large Model Routing',
              '24h Regional Carbon Intensity Forecasting',
              'OpenAI & Gemini API Compatible',
              'Audit-Ready kWh & CO₂e Impact Logs',
            ].map((item) => (
              <div
                key={item}
                className="flex items-start gap-2.5 rounded-xl border border-emerald-500/20 bg-slate-950/60 p-3.5 text-sm text-slate-200"
              >
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
