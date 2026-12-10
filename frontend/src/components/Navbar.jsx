import { Leaf, Cpu, Globe2, BarChart3, Sparkles, Settings, Building2, LogOut } from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: Sparkles },
  { id: 'ecoprompt', label: 'EcoPrompt', icon: Cpu },
  { id: 'greenroute', label: 'GreenRoute', icon: Globe2 },
  { id: 'dashboard', label: 'Dashboard', icon: BarChart3 },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Navbar({
  activeTab,
  setActiveTab,
  backendOnline,
  organizations,
  activeOrgId,
  onSelectOrg,
  user,
  onSignOut,
}) {
  return (
    <header className="sticky top-0 z-50 border-b border-slate-800/80 bg-[#060b0f]/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <button
          onClick={() => setActiveTab('overview')}
          className="flex items-center gap-3 text-left transition hover:opacity-90"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 shadow-lg shadow-emerald-500/20">
            <Leaf className="h-5 w-5 text-slate-950" strokeWidth={2.5} />
          </div>
          <div className="hidden sm:block">
            <div className="flex items-center gap-2">
              <span className="text-lg font-bold tracking-tight text-white">GreenCompute</span>
              <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                2.0 SaaS
              </span>
            </div>
            <p className="text-[11px] text-slate-400">Carbon-Aware AI Infrastructure</p>
          </div>
        </button>

        <nav className="hidden items-center gap-1 rounded-xl border border-slate-800 bg-slate-900/70 p-1 lg:flex">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-all ${
                  active
                    ? 'bg-emerald-500/15 text-emerald-300 shadow-inner ring-1 ring-emerald-500/30'
                    : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          {organizations && organizations.length > 0 && (
            <div className="flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-900/80 px-2.5 py-1.5">
              <Building2 className="h-3.5 w-3.5 text-emerald-400" />
              <select
                aria-label="Select organization workspace"
                value={activeOrgId || ''}
                onChange={(e) => onSelectOrg(e.target.value)}
                className="max-w-[140px] bg-transparent text-xs font-semibold text-slate-200 focus:outline-none"
              >
                {organizations.map((org) => (
                  <option key={org.id} value={org.id} className="bg-slate-900 text-slate-100">
                    {org.name} ({org.role})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div
            title={backendOnline ? 'FastAPI Engine Online' : 'Backend Connecting'}
            className="hidden items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/80 px-2.5 py-1.5 text-[11px] xl:flex"
          >
            <span className={`h-2 w-2 rounded-full ${backendOnline ? 'animate-pulse bg-emerald-400' : 'bg-amber-400'}`} />
            <span className="text-slate-300">{backendOnline ? 'API Live' : 'Offline'}</span>
          </div>

          {user && (
            <button
              onClick={onSignOut}
              title={`Sign out (${user.email})`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-900/80 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-rose-500/40 hover:text-rose-300"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          )}
        </div>
      </div>

      {/* Mobile Navigation */}
      <div className="flex border-t border-slate-800/80 px-2 py-1.5 lg:hidden">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
          const active = activeTab === id;
          return (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex flex-1 items-center justify-center gap-1 rounded-lg py-2 text-xs font-medium ${
                active ? 'bg-emerald-500/15 text-emerald-300' : 'text-slate-400'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {label}
            </button>
          );
        })}
      </div>
    </header>
  );
}
