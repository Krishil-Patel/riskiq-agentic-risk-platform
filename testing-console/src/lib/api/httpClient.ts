import type {
  AgentCallParams,
  AgentEndpoint,
} from '@/lib/flow/agentEndpoints'
import { AGENT_ENDPOINTS } from '@/lib/flow/agentEndpoints'
import type { InvestigateResponse } from '@/lib/flow/responseAdapter'
import type {
  ApiCallLog,
  AdjudicationStatus,
  AgentId,
  CommunicationChannel,
  HealthResponse,
  Horizon,
  MemoryEvent,
  MemoryStatus,
  ReviewRequest,
} from '@/types'
import { reviewEndpointFor } from '@/lib/flow/agentEndpoints'

const BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

function uid(): string {
  return Math.random().toString(36).slice(2, 10)
}

export async function rawRequest<T>(
  path: string,
  init?: RequestInit,
): Promise<{ data: T; status: number; latencyMs: number }> {
  const started = performance.now()
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  const latencyMs = Math.round(performance.now() - started)
  const text = await res.text()
  let data: T
  try {
    data = text ? (JSON.parse(text) as T) : ({} as T)
  } catch {
    throw Object.assign(new Error(text || res.statusText), { status: res.status })
  }
  if (!res.ok) {
    const detail = typeof data === 'object' && data && 'detail' in data ? String((data as { detail: unknown }).detail) : text
    throw Object.assign(new Error(detail || res.statusText), { status: res.status, body: data })
  }
  return { data, status: res.status, latencyMs }
}

export async function runAgentCall(
  agentId: AgentId,
  params: AgentCallParams,
): Promise<{ response: InvestigateResponse; log: ApiCallLog }> {
  const endpoint: AgentEndpoint = AGENT_ENDPOINTS[agentId]
  const path = endpoint.path(params)
  const body = endpoint.body?.(params)
  const started = performance.now()

  try {
    const { data, status, latencyMs } = await rawRequest<InvestigateResponse>(path, {
      method: endpoint.method,
      body: body ? JSON.stringify(body) : undefined,
    })
    return {
      response: data,
      log: {
        id: uid(),
        agentId,
        method: endpoint.method,
        url: `${BASE}${path}`,
        requestBody: body,
        responseBody: data,
        status,
        latencyMs,
        timestamp: new Date().toISOString(),
      },
    }
  } catch (err) {
    const latencyMs = Math.round(performance.now() - started)
    const error = err instanceof Error ? err.message : 'Request failed'
    const status = (err as { status?: number }).status ?? 0
    const responseBody = (err as { body?: unknown }).body
    throw Object.assign(new Error(error), {
      log: {
        id: uid(),
        agentId,
        method: endpoint.method,
        url: `${BASE}${path}`,
        requestBody: body,
        responseBody,
        status,
        latencyMs,
        timestamp: new Date().toISOString(),
        error,
      } satisfies ApiCallLog,
    })
  }
}

export async function submitReviewCall(
  agentId: 1 | 2 | 5 | 6 | 7 | 8 | 9,
  params: AgentCallParams,
  review: ReviewRequest,
): Promise<{ response: InvestigateResponse; log: ApiCallLog }> {
  const path = reviewEndpointFor(agentId as AgentId, params)
  if (!path) {
    throw new Error(`No review endpoint configured for Agent ${agentId}`)
  }

  const { data, status, latencyMs } = await rawRequest<InvestigateResponse>(path, {
    method: 'POST',
    body: JSON.stringify({
      thread_id: review.threadId,
      decision: review.decision,
      feedback: review.feedback,
    }),
  })

  return {
    response: data,
    log: {
      id: uid(),
      agentId,
      method: 'POST',
      url: `${BASE}${path}`,
      requestBody: { thread_id: review.threadId, decision: review.decision },
      responseBody: data,
      status,
      latencyMs,
      timestamp: new Date().toISOString(),
    },
  }
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await rawRequest<HealthResponse>('/health')
  if (!data.db) {
    throw new Error(
      'Connected service did not return a valid health response.',
    )
  }
  return data
}

export async function fetchCase(caseId: string) {
  const { data } = await rawRequest<Record<string, unknown>>(`/cases/${caseId}`)
  return data
}

export async function fetchForecastRun(runId: string, horizon: Horizon = 'daily') {
  const { data } = await rawRequest<Record<string, unknown>>(`/forecast-runs/${runId}?horizon=${horizon}`)
  return data
}

export async function fetchForecastExplanationDraft(runId: string, horizon: Horizon = 'daily') {
  const { data } = await rawRequest<Record<string, unknown>>(
    `/forecast-runs/${runId}/draft?horizon=${horizon}`,
  )
  return data
}

export async function fetchCustomerDraft(caseId: string) {
  const { data } = await rawRequest<Record<string, unknown>>(`/cases/${caseId}/customer/draft`)
  return data
}

export async function dispatchCustomerMessage(
  caseId: string,
  payload: {
    channel: CommunicationChannel
    recipient: string
    subject?: string | null
    body: string
    sender?: string | null
  },
): Promise<{ data: import('@/types').DispatchResult; log: ApiCallLog }> {
  const path = `/cases/${caseId}/customer/dispatch`
  const { data, status, latencyMs } = await rawRequest<import('@/types').DispatchResult>(path, {
    method: 'POST',
    body: JSON.stringify({
      channel: payload.channel,
      recipient: payload.recipient,
      subject: payload.subject ?? null,
      body: payload.body,
      sender: payload.sender ?? null,
    }),
  })

  return {
    data,
    log: {
      id: uid(),
      agentId: 6,
      method: 'POST',
      url: `${BASE}${path}`,
      requestBody: payload as unknown as Record<string, unknown>,
      responseBody: data,
      status,
      latencyMs,
      timestamp: new Date().toISOString(),
    },
  }
}

export async function fetchMemoryStatus(): Promise<MemoryStatus> {
  const { data } = await rawRequest<MemoryStatus>('/memory/status')
  return data
}

export async function fetchMemoryEvents(caseId?: string, limit = 20): Promise<MemoryEvent[]> {
  const query = new URLSearchParams()
  if (caseId) query.set('case_id', caseId)
  query.set('limit', String(limit))
  const { data } = await rawRequest<MemoryEvent[]>(`/memory/events?${query.toString()}`)
  return data
}

export async function seedDemoMemory(caseId = 'case_001') {
  const { data } = await rawRequest<Record<string, unknown>>(`/memory/seed-demo?case_id=${caseId}`, {
    method: 'POST',
  })
  return data
}

export async function resetDemoMemory() {
  const { data } = await rawRequest<Record<string, unknown>>('/memory/reset-demo', {
    method: 'POST',
  })
  return data
}

export async function fetchAdjudication(caseId: string): Promise<AdjudicationStatus> {
  const { data } = await rawRequest<AdjudicationStatus>(`/cases/${caseId}/adjudication`)
  return data
}

export async function fetchScenarios() {
  const { data } = await rawRequest<{ scenarios: unknown[] }>('/scenarios')
  return data.scenarios
}

export async function fetchReport(reportId: string) {
  const { data } = await rawRequest<Record<string, unknown>>(`/reports/${reportId}`)
  return data
}

export async function runReportDraft(
  reportId: string,
  threadId?: string,
): Promise<{ response: InvestigateResponse; log: ApiCallLog }> {
  const path = `/reports/${reportId}/draft`
  const body = threadId ? { thread_id: threadId } : undefined
  const { data, status, latencyMs } = await rawRequest<InvestigateResponse>(path, {
    method: 'POST',
    body: body ? JSON.stringify(body) : undefined,
  })
  return {
    response: data,
    log: {
      id: uid(),
      agentId: 9,
      method: 'POST',
      url: `${BASE}${path}`,
      requestBody: body,
      responseBody: data,
      status,
      latencyMs,
      timestamp: new Date().toISOString(),
    },
  }
}

export async function submitReportReview(
  reportId: string,
  review: ReviewRequest,
): Promise<{ response: InvestigateResponse; log: ApiCallLog }> {
  const path = `/reports/${reportId}/review`
  const { data, status, latencyMs } = await rawRequest<InvestigateResponse>(path, {
    method: 'POST',
    body: JSON.stringify({
      thread_id: review.threadId,
      decision: review.decision,
      feedback: review.feedback,
    }),
  })
  return {
    response: data,
    log: {
      id: uid(),
      agentId: 9,
      method: 'POST',
      url: `${BASE}${path}`,
      requestBody: { thread_id: review.threadId, decision: review.decision },
      responseBody: data,
      status,
      latencyMs,
      timestamp: new Date().toISOString(),
    },
  }
}
