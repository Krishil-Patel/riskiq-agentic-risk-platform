import type { AgentId } from '@/lib/agentRegistry'
import type { CommOptions, Horizon } from '@/types'

export interface AgentCallParams {
  executionId?: string
  featureSet?: string
  publicationId?: string
  modelVersion?: string
  experimentId?: string
  caseId?: string
  forecastRunId?: string
  reportId?: string
  horizon?: Horizon
  commOptions?: CommOptions
  threadId?: string
}

export interface AgentEndpoint {
  method: 'POST' | 'GET'
  path: (params: AgentCallParams) => string
  body?: (params: AgentCallParams) => Record<string, unknown> | undefined
}

export const AGENT_ENDPOINTS: Record<AgentId, AgentEndpoint> = {
  1: {
    method: 'POST',
    path: () => '/batch/incidents',
    body: ({ executionId, threadId }) => ({
      execution_id: executionId,
      ...(threadId ? { thread_id: threadId } : {}),
    }),
  },
  2: {
    method: 'POST',
    path: () => '/features/analyze',
    body: ({ featureSet, publicationId, threadId }) => ({
      feature_set: featureSet,
      publication_id: publicationId,
      ...(threadId ? { thread_id: threadId } : {}),
    }),
  },
  3: {
    method: 'POST',
    path: ({ caseId }) => `/cases/${caseId}/investigate`,
  },
  4: {
    method: 'POST',
    path: ({ caseId }) => `/cases/${caseId}/anomaly/investigate`,
  },
  5: {
    method: 'POST',
    path: ({ forecastRunId }) => `/forecast-runs/${forecastRunId}/explain`,
    body: ({ horizon }) => ({ horizon: horizon ?? 'daily' }),
  },
  6: {
    method: 'POST',
    path: ({ caseId }) => `/cases/${caseId}/customer/draft`,
    body: ({ commOptions }) =>
      commOptions
        ? {
            template_id: commOptions.template_id,
            channel: commOptions.channel,
            language: commOptions.language,
          }
        : {},
  },
  7: {
    method: 'POST',
    path: ({ caseId }) => `/cases/${caseId}/workflow/coordinate`,
  },
  8: {
    method: 'POST',
    path: () => '/models/validate',
    body: ({ modelVersion, experimentId, threadId }) => ({
      model_version: modelVersion,
      experiment_id: experimentId,
      ...(threadId ? { thread_id: threadId } : {}),
    }),
  },
  9: {
    method: 'POST',
    path: ({ reportId }) => `/reports/${reportId}/draft`,
  },
}

export const REVIEW_ENDPOINTS: Partial<Record<AgentId, (params: AgentCallParams) => string>> = {
  1: ({ executionId }) => `/batch/incidents/${executionId}/review`,
  2: ({ featureSet }) => `/features/${featureSet}/review`,
  5: ({ forecastRunId }) => `/forecast-runs/${forecastRunId}/review`,
  6: ({ caseId }) => `/cases/${caseId}/customer/review`,
  7: ({ caseId }) => `/cases/${caseId}/workflow/review`,
  8: ({ modelVersion }) => `/models/${modelVersion}/review`,
  9: ({ reportId }) => `/reports/${reportId}/review`,
}

export function reviewEndpointFor(agentId: AgentId, params: AgentCallParams): string | null {
  const fn = REVIEW_ENDPOINTS[agentId]
  if (!fn) return null
  return fn(params)
}
