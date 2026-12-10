const API_BASE = (import.meta.env.VITE_API_BASE_URL?.trim() || '') + '/api';

let _authToken = null;
let _orgId = null;

export function setApiContext({ token, orgId }) {
  if (token !== undefined) _authToken = token;
  if (orgId !== undefined) _orgId = orgId;
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (_authToken) {
    headers['Authorization'] = `Bearer ${_authToken}`;
  }
  if (_orgId) {
    headers['X-Organization-Id'] = _orgId;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errJson = await res.json();
      message = errJson.detail || errJson.message || message;
    } catch {
      const text = await res.text();
      if (text) message = text;
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  health: () => request('/health'),
  getMe: () => request('/auth/me'),
  createOrganization: (name) =>
    request('/organizations', {
      method: 'POST',
      body: JSON.stringify({ name }),
    }),
  getOrgSettings: (orgId) => request(`/organizations/${orgId}/settings`),
  updateRoutingRules: (orgId, rules) =>
    request(`/organizations/${orgId}/routing-rules`, {
      method: 'PUT',
      body: JSON.stringify(rules),
    }),
  listMembers: (orgId) => request(`/organizations/${orgId}/members`),
  inviteMember: (orgId, payload) =>
    request(`/organizations/${orgId}/members`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateMemberRole: (orgId, memberId, role) =>
    request(`/organizations/${orgId}/members/${memberId}`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }),
  removeMember: (orgId, memberId) =>
    request(`/organizations/${orgId}/members/${memberId}`, {
      method: 'DELETE',
    }),
  runEcoPrompt: (payload) =>
    request('/ecoprompt', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getRegions: () => request('/greenroute/regions'),
  previewGreenRoute: (payload) =>
    request('/greenroute/preview', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  scheduleGreenRoute: (payload) =>
    request('/greenroute/schedule', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getDashboard: ({ rangePreset = '30d', startDate = '', endDate = '' } = {}) => {
    const params = new URLSearchParams();
    if (rangePreset) params.set('range_preset', rangePreset);
    if (rangePreset === 'custom' && startDate) params.set('start_date', startDate);
    if (rangePreset === 'custom' && endDate) params.set('end_date', endDate);
    const qs = params.toString();
    return request(`/dashboard${qs ? `?${qs}` : ''}`);
  },
  exportReport: (payload) =>
    request('/dashboard/export', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
