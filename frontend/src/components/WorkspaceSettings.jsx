import { useCallback, useEffect, useState } from 'react';
import {
  Settings,
  Users,
  Cpu,
  Globe2,
  UserPlus,
  Trash2,
  Building2,
  CheckCircle2,
  AlertCircle,
  Shield,
} from 'lucide-react';
import { api } from '../api/client';
import { isSupabaseConfigured, supabase } from '../lib/supabase';

export default function WorkspaceSettings({
  activeOrg,
  organizations,
  onOrgCreated,
  onSelectOrg,
  user,
  healthInfo,
}) {
  const [subTab, setSubTab] = useState('routing'); // routing | team | carbon | account
  const [rules, setRules] = useState({
    small_threshold: 0.18,
    complexity_threshold: 0.55,
    enable_quality_escalation: true,
    preferred_provider: 'gemini',
    gemini_classifier_model: 'gemini-3.5-flash-lite',
    gemini_small_model: 'gemini-3.5-flash-lite',
    gemini_medium_model: 'gemini-4-hydrogen',
    gemini_large_model: 'gemini-4-carbon',
    baseline_large_model: 'gemini-4-carbon',
    openai_light_model: 'gpt-4o-mini',
    openai_adv_model: 'gpt-4o',
  });
  const [members, setMembers] = useState([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('member');
  const [newOrgName, setNewOrgName] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [saving, setSaving] = useState(false);

  const isAdmin = activeOrg?.role === 'owner' || activeOrg?.role === 'admin';

  const loadWorkspaceData = useCallback(async () => {
    if (!activeOrg?.id) return;
    try {
      const [settingsRes, membersRes] = await Promise.all([
        api.getOrgSettings(activeOrg.id),
        api.listMembers(activeOrg.id),
      ]);
      if (settingsRes?.routing_rules) setRules(settingsRes.routing_rules);
      setMembers(membersRes?.members || []);
    } catch (err) {
      setErrorMsg(err.message);
    }
  }, [activeOrg?.id]);

  useEffect(() => {
    loadWorkspaceData();
  }, [loadWorkspaceData]);

  const handleSaveRules = async (e) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg('');
    setErrorMsg('');
    try {
      const res = await api.updateRoutingRules(activeOrg.id, {
        ...rules,
        small_threshold: Number(rules.small_threshold ?? 0.32),
        complexity_threshold: Number(rules.complexity_threshold),
      });
      setRules(res.routing_rules);
      setStatusMsg('Routing rules saved for this organization.');
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleInvite = async (e) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    setSaving(true);
    setStatusMsg('');
    setErrorMsg('');
    try {
      await api.inviteMember(activeOrg.id, { email: inviteEmail.trim(), role: inviteRole });
      setInviteEmail('');
      setStatusMsg('Team member added/updated.');
      loadWorkspaceData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleRoleChange = async (memberId, role) => {
    setErrorMsg('');
    try {
      await api.updateMemberRole(activeOrg.id, memberId, role);
      loadWorkspaceData();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleRemoveMember = async (memberId) => {
    setErrorMsg('');
    try {
      await api.removeMember(activeOrg.id, memberId);
      loadWorkspaceData();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleCreateOrg = async (e) => {
    e.preventDefault();
    if (!newOrgName.trim()) return;
    setSaving(true);
    setErrorMsg('');
    setStatusMsg('');
    try {
      const res = await api.createOrganization(newOrgName.trim());
      setNewOrgName('');
      setStatusMsg(`Created workspace "${res.organization.name}".`);
      if (onOrgCreated) onOrgCreated(res.organization);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordReset = async () => {
    if (!isSupabaseConfigured || !user?.email) return;
    try {
      const { error } = await supabase.auth.resetPasswordForEmail(user.email, {
        redirectTo: window.location.origin,
      });
      if (error) throw error;
      setStatusMsg(`Password reset email sent to ${user.email}.`);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div>
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-400">
          <Settings className="h-4 w-4" />
          Workspace &amp; Platform Administration
        </div>
        <h2 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
          {activeOrg?.name || 'Organization'} Settings
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          Configure AI model routing rules, inspect backend carbon/AI provider status, manage team RBAC, and switch workspaces.
        </p>
      </div>

      {/* Sub-navigation */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'routing', label: 'Model & Routing Rules', icon: Cpu },
          { id: 'team', label: 'Team & Workspaces', icon: Users },
          { id: 'carbon', label: 'Provider Integrations', icon: Globe2 },
          { id: 'account', label: 'Account Security', icon: Shield },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => {
              setSubTab(id);
              setStatusMsg('');
              setErrorMsg('');
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-xs font-semibold transition ${
              subTab === id
                ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/40'
                : 'border border-slate-800 bg-slate-900/70 text-slate-400 hover:text-white'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {statusMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
          {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {errorMsg}
        </div>
      )}

      {/* 1. Model & Routing Rules */}
      {subTab === 'routing' && (
        <form onSubmit={handleSaveRules} className="glass-card rounded-2xl p-6 space-y-5">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white">Configurable AI Models &amp; Routing Thresholds</h3>
            {!isAdmin && (
              <span className="rounded-full bg-amber-500/15 px-3 py-1 text-[11px] text-amber-300">
                Read-only (Requires Admin/Owner)
              </span>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-400">
                Complexity Escalation Threshold ({Math.round(rules.complexity_threshold * 100)} / 100)
              </label>
              <input
                type="range"
                min={0.15}
                max={0.85}
                step={0.05}
                disabled={!isAdmin}
                value={rules.complexity_threshold}
                onChange={(e) => setRules({ ...rules, complexity_threshold: Number(e.target.value) })}
                className="mt-2 w-full accent-emerald-400"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Preferred AI Provider</label>
              <select
                disabled={!isAdmin}
                value={rules.preferred_provider}
                onChange={(e) => setRules({ ...rules, preferred_provider: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white"
              >
                <option value="auto">Auto (First Available Configured Provider)</option>
                <option value="openai">OpenAI (with Gemini fallback)</option>
                <option value="gemini">Google Gemini (with OpenAI fallback)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">OpenAI Lightweight Model ID</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.openai_light_model}
                onChange={(e) => setRules({ ...rules, openai_light_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">OpenAI Advanced Model ID</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.openai_adv_model}
                onChange={(e) => setRules({ ...rules, openai_adv_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Gemini Classifier Model (JSON)</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.gemini_classifier_model || 'gemini-3.5-flash-lite'}
                onChange={(e) => setRules({ ...rules, gemini_classifier_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Gemini Small Tier Model</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.gemini_small_model || 'gemini-3.5-flash-lite'}
                onChange={(e) => setRules({ ...rules, gemini_small_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Gemini Medium Tier Model</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.gemini_medium_model || 'gemini-4-hydrogen'}
                onChange={(e) => setRules({ ...rules, gemini_medium_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Gemini Large Tier Model</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.gemini_large_model || 'gemini-4-carbon'}
                onChange={(e) => setRules({ ...rules, gemini_large_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400">Counterfactual Baseline Large Model</label>
              <input
                type="text"
                disabled={!isAdmin}
                value={rules.baseline_large_model || 'gemini-4-carbon'}
                onChange={(e) => setRules({ ...rules, baseline_large_model: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 font-mono text-sm text-white"
              />
            </div>
          </div>

          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3">
            <span className="text-sm text-slate-200">
              Enable Automatic Quality Check &amp; Escalation to Advanced Model
            </span>
            <input
              type="checkbox"
              disabled={!isAdmin}
              checked={rules.enable_quality_escalation}
              onChange={(e) => setRules({ ...rules, enable_quality_escalation: e.target.checked })}
              className="h-4 w-4 accent-emerald-500"
            />
          </label>

          {isAdmin && (
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 px-6 py-2.5 text-sm font-bold text-slate-950 transition hover:brightness-110 disabled:opacity-50"
            >
              {saving ? 'Saving...' : 'Save Routing Configuration'}
            </button>
          )}
        </form>
      )}

      {/* 2. Team & Workspaces */}
      {subTab === 'team' && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="glass-card rounded-2xl p-6 lg:col-span-7 space-y-5">
            <h3 className="text-base font-bold text-white">Organization Members &amp; RBAC</h3>

            {isAdmin && (
              <form onSubmit={handleInvite} className="flex flex-wrap gap-2">
                <input
                  type="email"
                  required
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="teammate@company.com"
                  className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  <option value="admin">Admin</option>
                  <option value="member">Member</option>
                  <option value="viewer">Viewer</option>
                </select>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950"
                >
                  <UserPlus className="h-3.5 w-3.5" />
                  Add
                </button>
              </form>
            )}

            <div className="divide-y divide-slate-800/70">
              {members.map((m) => (
                <div key={m.id} className="flex items-center justify-between py-3 text-xs">
                  <div>
                    <p className="font-semibold text-white">{m.full_name || m.email}</p>
                    <p className="text-slate-400">{m.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      disabled={!isAdmin || m.role === 'owner'}
                      value={m.role}
                      onChange={(e) => handleRoleChange(m.id, e.target.value)}
                      className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200"
                    >
                      <option value="owner">owner</option>
                      <option value="admin">admin</option>
                      <option value="member">member</option>
                      <option value="viewer">viewer</option>
                    </select>
                    {isAdmin && m.role !== 'owner' && (
                      <button
                        onClick={() => handleRemoveMember(m.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-500/10 hover:text-rose-400"
                        title="Remove member"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card rounded-2xl p-6 lg:col-span-5 space-y-5">
            <h3 className="text-base font-bold text-white">Create New Organization</h3>
            <form onSubmit={handleCreateOrg} className="space-y-3">
              <input
                type="text"
                required
                minLength={2}
                value={newOrgName}
                onChange={(e) => setNewOrgName(e.target.value)}
                placeholder="New Organization Name"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
              />
              <button
                type="submit"
                disabled={saving}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-400 px-4 py-2.5 text-xs font-bold text-slate-950"
              >
                <Building2 className="h-4 w-4" />
                Create &amp; Switch Workspace
              </button>
            </form>

            <div className="border-t border-slate-800 pt-4 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Your Workspaces</p>
              {organizations.map((org) => (
                <button
                  key={org.id}
                  onClick={() => onSelectOrg(org.id)}
                  className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-xs transition ${
                    org.id === activeOrg?.id
                      ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/40'
                      : 'bg-slate-950/60 text-slate-300 hover:bg-slate-800/60'
                  }`}
                >
                  <span className="font-semibold">{org.name}</span>
                  <span className="font-mono uppercase text-[10px]">{org.role}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 3. Provider Integrations (Backend-only secrets status) */}
      {subTab === 'carbon' && (
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-base font-bold text-white">Backend API Provider Status</h3>
          <p className="text-xs text-slate-400">
            For security, all API keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ELECTRICITY_MAPS_API_KEY`,
            `WATTTIME_USERNAME`, `SUPABASE_SERVICE_ROLE_KEY`) are stored exclusively in backend environment variables
            and are never exposed to browser JavaScript.
          </p>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { name: 'OpenAI API', active: healthInfo?.ai_providers?.openai, env: 'OPENAI_API_KEY' },
              { name: 'Google Gemini API', active: healthInfo?.ai_providers?.gemini, env: 'GEMINI_API_KEY' },
              { name: 'Electricity Maps', active: healthInfo?.carbon_providers?.electricity_maps, env: 'ELECTRICITY_MAPS_API_KEY' },
              { name: 'WattTime API', active: healthInfo?.carbon_providers?.watttime, env: 'WATTTIME_USERNAME' },
            ].map((item) => (
              <div key={item.name} className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">{item.name}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      item.active
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : 'bg-amber-500/15 text-amber-300'
                    }`}
                  >
                    {item.active ? 'Connected' : 'Demo Fallback'}
                  </span>
                </div>
                <p className="mt-2 font-mono text-[11px] text-slate-500">{item.env}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. Account Security */}
      {subTab === 'account' && (
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-base font-bold text-white">Account Profile &amp; Session</h3>
          <div className="grid gap-4 sm:grid-cols-3 text-xs">
            <div className="rounded-xl bg-slate-950/60 p-4">
              <p className="text-slate-400">Email</p>
              <p className="mt-1 font-semibold text-white">{user?.email}</p>
            </div>
            <div className="rounded-xl bg-slate-950/60 p-4">
              <p className="text-slate-400">Authentication Mode</p>
              <p className="mt-1 font-mono font-semibold text-emerald-400">{user?.auth_mode}</p>
            </div>
            <div className="rounded-xl bg-slate-950/60 p-4">
              <p className="text-slate-400">Workspace Role</p>
              <p className="mt-1 font-mono font-semibold uppercase text-sky-300">{activeOrg?.role}</p>
            </div>
          </div>

          {isSupabaseConfigured && (
            <button
              onClick={handlePasswordReset}
              className="rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:border-emerald-500/40"
            >
              Send Password Reset Email
            </button>
          )}
        </div>
      )}
    </div>
  );
}
