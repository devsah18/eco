import { useCallback, useEffect, useState } from 'react';
import { api, setApiContext } from './api/client';
import { isSupabaseConfigured, supabase } from './lib/supabase';
import AuthScreen from './components/AuthScreen';
import Navbar from './components/Navbar';
import OverviewSection from './components/OverviewSection';
import EcoPromptStudio from './components/EcoPromptStudio';
import GreenRouteScheduler from './components/GreenRouteScheduler';
import ImpactDashboard from './components/ImpactDashboard';
import WorkspaceSettings from './components/WorkspaceSettings';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [backendOnline, setBackendOnline] = useState(false);
  const [healthInfo, setHealthInfo] = useState(null);
  const [sessionReady, setSessionReady] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [activeOrgId, setActiveOrgId] = useState(null);
  const [dashboardData, setDashboardData] = useState(null);
  const [dateFilter, setDateFilter] = useState({
    rangePreset: '30d',
    startDate: '',
    endDate: '',
  });

  const loadWorkspaceAndTelemetry = useCallback(
    async (preferredOrgId = null, filterOverride = null) => {
      const activeFilter = filterOverride || dateFilter;
      try {
        const [health, me] = await Promise.all([api.health(), api.getMe()]);
        setBackendOnline(health?.status === 'ok');
        setHealthInfo(health);
        setUser(me.user);
        const orgs = me.organizations || [];
        setOrganizations(orgs);

        if (orgs.length > 0) {
          const nextOrgId =
            preferredOrgId && orgs.some((o) => o.id === preferredOrgId)
              ? preferredOrgId
              : orgs[0].id;
          setActiveOrgId(nextOrgId);
          setApiContext({ orgId: nextOrgId });
          const dash = await api.getDashboard(activeFilter);
          setDashboardData(dash);
        } else {
          setActiveOrgId(null);
          setDashboardData(null);
        }
      } catch {
        setBackendOnline(false);
      }
    },
    [dateFilter]
  );

  useEffect(() => {
    let mounted = true;

    async function initAuth() {
      if (!isSupabaseConfigured) {
        // Local demo mode: allow entering directly or via AuthScreen
        setApiContext({ token: 'local-demo-token' });
        setIsAuthenticated(true);
        await loadWorkspaceAndTelemetry();
        if (mounted) setSessionReady(true);
        return;
      }

      const { data } = await supabase.auth.getSession();
      const session = data?.session;
      if (session?.access_token) {
        setApiContext({ token: session.access_token });
        setIsAuthenticated(true);
        await loadWorkspaceAndTelemetry();
      } else {
        setIsAuthenticated(false);
      }
      if (mounted) setSessionReady(true);
    }

    initAuth();

    let subscription = null;
    if (isSupabaseConfigured && supabase) {
      const res = supabase.auth.onAuthStateChange(async (_event, session) => {
        if (session?.access_token) {
          setApiContext({ token: session.access_token });
          setIsAuthenticated(true);
          await loadWorkspaceAndTelemetry();
        } else {
          setApiContext({ token: null, orgId: null });
          setIsAuthenticated(false);
          setUser(null);
          setOrganizations([]);
          setDashboardData(null);
        }
      });
      subscription = res.data.subscription;
    }

    return () => {
      mounted = false;
      if (subscription) subscription.unsubscribe();
    };
  }, [loadWorkspaceAndTelemetry]);

  const handleSelectOrg = async (orgId) => {
    setActiveOrgId(orgId);
    setApiContext({ orgId });
    try {
      const dash = await api.getDashboard(dateFilter);
      setDashboardData(dash);
    } catch {
      // handled by UI
    }
  };

  const handleDateFilterChange = async (nextFilter) => {
    setDateFilter(nextFilter);
    try {
      const dash = await api.getDashboard(nextFilter);
      setDashboardData(dash);
    } catch {
      // handled by UI
    }
  };

  const handleCreateOrg = async (name) => {
    const res = await api.createOrganization(name);
    await loadWorkspaceAndTelemetry(res.organization.id);
  };

  const handleSignOut = async () => {
    if (isSupabaseConfigured && supabase) {
      await supabase.auth.signOut();
    } else {
      setIsAuthenticated(false);
      setApiContext({ token: null, orgId: null });
    }
  };

  if (!sessionReady) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#060b0f] text-sm text-slate-400">
        Initializing GreenCompute 3.0...
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <AuthScreen
        onDemoLogin={async () => {
          setApiContext({ token: 'local-demo-token' });
          setIsAuthenticated(true);
          await loadWorkspaceAndTelemetry();
        }}
        onAuthSuccess={async (session) => {
          setApiContext({ token: session.access_token });
          setIsAuthenticated(true);
          await loadWorkspaceAndTelemetry();
        }}
      />
    );
  }

  if (organizations.length === 0 && backendOnline) {
    return <AuthScreen needsOrgOnboarding onCreateOrg={handleCreateOrg} />;
  }

  const activeOrg = organizations.find((o) => o.id === activeOrgId) || organizations[0] || null;

  return (
    <div className="min-h-screen bg-[#060b0f] text-slate-100">
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        backendOnline={backendOnline}
        organizations={organizations}
        activeOrgId={activeOrgId}
        onSelectOrg={handleSelectOrg}
        user={user}
        onSignOut={handleSignOut}
      />

      <main className="mx-auto max-w-7xl px-4 pt-8 sm:px-6 lg:px-8">
        {activeTab === 'overview' && (
          <OverviewSection setActiveTab={setActiveTab} kpis={dashboardData?.kpis} />
        )}
        {activeTab === 'ecoprompt' && (
          <EcoPromptStudio
            onTelemetryUpdate={() => loadWorkspaceAndTelemetry(activeOrgId)}
            healthInfo={healthInfo}
            onOpenSettings={() => setActiveTab('settings')}
          />
        )}
        {activeTab === 'greenroute' && (
          <GreenRouteScheduler
            onTelemetryUpdate={() => loadWorkspaceAndTelemetry(activeOrgId)}
          />
        )}
        {activeTab === 'dashboard' && (
          <ImpactDashboard
            data={dashboardData}
            dateFilter={dateFilter}
            onDateFilterChange={handleDateFilterChange}
            onRefresh={() => loadWorkspaceAndTelemetry(activeOrgId)}
          />
        )}
        {activeTab === 'settings' && (
          <WorkspaceSettings
            activeOrg={activeOrg}
            organizations={organizations}
            onOrgCreated={(org) => loadWorkspaceAndTelemetry(org.id)}
            onSelectOrg={handleSelectOrg}
            user={user}
            healthInfo={healthInfo}
          />
        )}
      </main>

      <footer className="border-t border-slate-800/70 bg-[#05090d] py-6 text-center text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 sm:flex-row sm:px-6 lg:px-8">
          <p>© {new Date().getFullYear()} GreenCompute Inc. — Multi-Tenant Sustainable AI Platform.</p>
          <p className="font-mono text-[11px] text-slate-400">
            React + Tailwind + Python FastAPI + Supabase RLS · GHG Protocol Aligned
          </p>
        </div>
      </footer>
    </div>
  );
}
