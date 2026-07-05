import type { TestingConsoleApi } from './types'

const BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  return res.json() as Promise<T>
}

export const httpApi: TestingConsoleApi = {
  getHealth: () => request('/health'),
  getDashboardMetrics: () => request('/dashboard/metrics'),
  listCases: () => request('/cases'),
  getCase: (caseId) => request(`/cases/${caseId}`),
  listForecastRuns: () => request('/forecast-runs'),
  getForecastRun: (runId) => request(`/forecast-runs/${runId}`),
  listRuns: () => request('/runs'),
  listApprovals: () => request('/approvals'),
  listLogs: (filters) => {
    const params = new URLSearchParams()
    if (filters?.agent_id) params.set('agent_id', String(filters.agent_id))
    if (filters?.status) params.set('status', filters.status)
    if (filters?.case_id) params.set('case_id', filters.case_id)
    if (filters?.trigger) params.set('trigger', filters.trigger)
    const q = params.toString()
    return request(`/audit-logs${q ? `?${q}` : ''}`)
  },
  runInvestigation: (caseId, trigger) =>
    request(`/cases/${caseId}/workflow/coordinate`, {
      method: 'POST',
      body: JSON.stringify({ trigger }),
    }),
  runForecastExplanation: (runId, horizon) =>
    request(`/forecast-runs/${runId}/explain`, {
      method: 'POST',
      body: JSON.stringify({ horizon }),
    }),
  runCustomerComm: (caseId, opts) =>
    request(`/cases/${caseId}/customer/draft`, {
      method: 'POST',
      body: JSON.stringify(opts),
    }),
  submitApproval: (id, decision, comment) =>
    request(`/approvals/${id}`, {
      method: 'POST',
      body: JSON.stringify({ decision, comment }),
    }),
  getCustomerDraft: (caseId) => request(`/cases/${caseId}/customer/draft`),
}
