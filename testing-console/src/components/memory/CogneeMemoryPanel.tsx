import { useEffect, useMemo, useState } from 'react'
import { Brain } from 'lucide-react'
import { Chip } from '@/components/ui/Chip'
import { EmptyState } from '@/components/ui/EmptyState'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { fetchMemoryEvents, fetchMemoryStatus } from '@/lib/api/httpClient'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { AGENTS } from '@/lib/agentRegistry'
import type { AgentId, AgentRunResult, MemoryEvent, MemoryStatus } from '@/types'
import { formatDate } from '@/lib/utils'

export interface MemoryContextItem {
  agentId?: AgentId
  label: string
  memoryType?: 'authoritative' | 'episodic' | 'reference' | 'upstream_context'
  context?: string | null
}

interface CogneeMemoryPanelProps {
  lookupId?: string | null
  loadGlobalEvents?: boolean
  agentResults?: AgentRunResult[]
  runMemoryContexts?: MemoryContextItem[]
  memoryEventsFromRun?: MemoryEvent[]
  memoryInfluenceSummary?: string | null
  hasRun?: boolean
}

function eventLabel(eventType: string): string {
  return eventType.replace(/_/g, ' ')
}

function formatMemoryLabel(value: string): string {
  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase())
}

export function CogneeMemoryPanel({
  lookupId,
  loadGlobalEvents = false,
  agentResults = [],
  runMemoryContexts = [],
  memoryEventsFromRun = [],
  memoryInfluenceSummary,
  hasRun = false,
}: CogneeMemoryPanelProps) {
  const useMock = resolveUseMock()
  const [status, setStatus] = useState<MemoryStatus | null>(null)
  const [events, setEvents] = useState<MemoryEvent[]>([])

  useEffect(() => {
    if (useMock) {
      setStatus({
        enabled: true,
        recall_top_k: 2,
        memory_context_max_chars: 4000,
        storage_path: 'mock',
        datasets: {
          ops_runbooks: 'ops_runbooks',
          feature_catalog: 'feature_catalog',
          model_standards: 'model_standards',
          fraud_investigation: 'fraud_investigation',
          anomaly_investigation: 'anomaly_investigation',
          workflow_coordination: 'workflow_coordination',
          customer_communication: 'customer_communication',
          forecast_explanation: 'forecast_explanation',
          reporting_narrative: 'reporting_narrative',
          customer_comms_policy: 'customer_comms_policy',
          workflow_guidance: 'workflow_guidance',
          reporting_guidance: 'reporting_guidance',
        },
        dataset_details: {
          ops_runbooks: { name: 'ops_runbooks', memory_type: 'reference', authoritative_source: 'policy_repository', retrieval_backend: 'cognee', implemented: true, agents: [1], writable: false },
          feature_catalog: { name: 'feature_catalog', memory_type: 'reference', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [2], writable: false },
          model_standards: { name: 'model_standards', memory_type: 'reference', authoritative_source: 'policy_repository', retrieval_backend: 'cognee', implemented: true, agents: [8], writable: false },
          fraud_investigation: { name: 'fraud_investigation', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [3], writable: true },
          anomaly_investigation: { name: 'anomaly_investigation', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [4], writable: true },
          forecast_explanation: { name: 'forecast_explanation', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [5], writable: true },
          customer_communication: { name: 'customer_communication', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [6], writable: true },
          workflow_coordination: { name: 'workflow_coordination', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [7], writable: true },
          reporting_narrative: { name: 'reporting_narrative', memory_type: 'episodic', authoritative_source: 'sqlite', retrieval_backend: 'cognee', implemented: true, agents: [9], writable: true },
          customer_comms_policy: { name: 'customer_comms_policy', memory_type: 'reference', authoritative_source: 'policy_repository', retrieval_backend: 'cognee', implemented: true, agents: [6], writable: false },
          workflow_guidance: { name: 'workflow_guidance', memory_type: 'reference', authoritative_source: 'policy_repository', retrieval_backend: 'cognee', implemented: true, agents: [7], writable: false },
          reporting_guidance: { name: 'reporting_guidance', memory_type: 'reference', authoritative_source: 'policy_repository', retrieval_backend: 'cognee', implemented: true, agents: [9], writable: false },
        },
      })
      setEvents([])
      return
    }

    fetchMemoryStatus()
      .then(setStatus)
      .catch(() => setStatus(null))

    if (lookupId) {
      fetchMemoryEvents(lookupId, 12)
        .then(setEvents)
        .catch(() => setEvents([]))
      return
    }

    if (loadGlobalEvents) {
      fetchMemoryEvents(undefined, 12)
        .then(setEvents)
        .catch(() => setEvents([]))
      return
    }

    setEvents([])
  }, [lookupId, loadGlobalEvents, useMock, hasRun, agentResults.length])

  const influenceSummary = useMemo(() => {
    if (memoryInfluenceSummary?.trim()) {
      return memoryInfluenceSummary.trim()
    }
    const agent7 = agentResults.find((result) => result.agent_id === 7)
    if (agent7?.memory_influence_summary?.trim()) {
      return agent7.memory_influence_summary.trim()
    }
    const note = agent7?.output?.memory_influence_note
    return typeof note === 'string' && note.trim() ? note.trim() : null
  }, [agentResults, memoryInfluenceSummary])

  const recalledFromRun = useMemo(() => {
    const fromContextSources = agentResults.flatMap((result) =>
      (result.context_sources ?? [])
        .filter((source) => source.context)
        .map((source) => ({
          agentId: result.agent_id,
          label: source.label,
          memoryType: source.memory_type,
          context: source.context,
        })),
    )
    const fromAgents = agentResults
      .filter((result) => result.memory_context)
      .map((result) => ({
        agentId: result.agent_id,
        label: `${AGENTS[result.agent_id]?.shortName ?? `Agent ${result.agent_id}`} memory`,
        memoryType: 'episodic' as const,
        context: result.memory_context,
      }))
    const merged = [...runMemoryContexts, ...fromContextSources, ...fromAgents]
    const seen = new Set<string>()
    return merged.filter((item) => {
      const key = `${item.label}:${item.memoryType ?? 'x'}:${item.context ?? ''}`
      if (seen.has(key)) return false
      seen.add(key)
      return Boolean(item.context?.trim())
    })
  }, [agentResults, runMemoryContexts])

  const runEvents = useMemo(() => {
    const fromAgents = agentResults.flatMap((result) => result.memory_events ?? [])
    const combined = [...memoryEventsFromRun, ...fromAgents, ...events]
    const seen = new Set<string>()
    return combined.filter((event) => {
      const key = event.id ?? `${event.event_type}-${event.timestamp}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
  }, [agentResults, events, memoryEventsFromRun])

  const datasetGroups = useMemo(() => {
    const details = status?.dataset_details
    if (!details) {
      return {
        episodic: Object.entries(status?.datasets ?? {}).map(([key, value]) => ({ key, name: value })),
        reference: [] as Array<{ key: string; name: string }>,
      }
    }

    return Object.entries(details).reduce(
      (groups, [key, value]) => {
        groups[value.memory_type].push({ key, name: value.name })
        return groups
      },
      {
        episodic: [] as Array<{ key: string; name: string }>,
        reference: [] as Array<{ key: string; name: string }>,
      },
    )
  }, [status])

  const contextGroups = useMemo(() => {
    return recalledFromRun.reduce(
      (groups, item) => {
        const key = item.memoryType ?? 'episodic'
        groups[key].push(item)
        return groups
      },
      {
        authoritative: [] as MemoryContextItem[],
        reference: [] as MemoryContextItem[],
        upstream_context: [] as MemoryContextItem[],
        episodic: [] as MemoryContextItem[],
      },
    )
  }, [recalledFromRun])

  const writeDecisionEvents = useMemo(
    () =>
      runEvents.filter((event) => {
        const operation = typeof event.payload?.operation === 'string' ? event.payload.operation : ''
        return ['improved', 'remembered', 'forgotten', 'skipped', 'error'].includes(operation)
      }),
    [runEvents],
  )

  const historyEvents = useMemo(
    () =>
      runEvents.filter((event) => {
        const operation = typeof event.payload?.operation === 'string' ? event.payload.operation : ''
        return !['improved', 'remembered', 'forgotten', 'skipped'].includes(operation)
      }),
    [runEvents],
  )

  function sectionTitle(memoryType: 'authoritative' | 'reference' | 'upstream_context' | 'episodic'): string {
    if (memoryType === 'authoritative') return 'Authoritative data'
    if (memoryType === 'reference') return 'Reference guidance'
    if (memoryType === 'upstream_context') return 'Current upstream explanation'
    return 'Prior approved memory'
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Brain className="h-4 w-4 text-info" />
        <span className="text-sm font-medium">Cognee Memory</span>
        <StatusBadge status={status?.enabled ? 'success' : 'queued'} />
        {status?.enabled && (
          <Chip label={`window ${status.recall_top_k}`} variant="template" />
        )}
      </div>

      {status && (
        <div className="space-y-2">
          <div>
            <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">Prior approved memory</p>
            <div className="flex flex-wrap gap-1.5">
              {datasetGroups.episodic.map(({ key, name }) => (
                <Chip key={key} label={formatMemoryLabel(name)} variant="source" />
              ))}
            </div>
          </div>
          {datasetGroups.reference.length > 0 && (
            <div>
              <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">Reference guidance</p>
              <div className="flex flex-wrap gap-1.5">
                {datasetGroups.reference.map(({ key, name }) => (
                  <Chip key={key} label={formatMemoryLabel(name)} variant="template" />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {influenceSummary && (
        <div className="rounded-lg border border-info/40 bg-info/10 p-3">
          <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-info">
            How memory influenced this run
          </p>
          <p className="text-xs leading-relaxed text-foreground">{influenceSummary}</p>
        </div>
      )}

      <div className="space-y-3">
        <p className="text-xs font-medium text-muted-foreground">Recalled context</p>
        {!hasRun ? (
          <EmptyState title="No run yet" description="Run an agent flow to see Cognee recall injected into prompts." />
        ) : recalledFromRun.length === 0 ? (
          <EmptyState
            title="No prior context recalled"
            description="Approve a run, then re-run a similar scenario to surface Cognee recall."
          />
        ) : (
          (['authoritative', 'reference', 'upstream_context', 'episodic'] as const).map((memoryType) =>
            contextGroups[memoryType].length > 0 ? (
              <div key={memoryType} className="space-y-2">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                  {sectionTitle(memoryType)}
                </p>
                {contextGroups[memoryType].map((item, index) => (
                  <div key={`${memoryType}-${item.label}-${item.agentId ?? 'x'}-${index}`} className="rounded-lg border border-border bg-muted/20 p-3">
                    <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">{item.label}</p>
                    <pre className="max-h-40 overflow-y-auto whitespace-pre-wrap font-sans text-xs leading-relaxed text-foreground">
                      {item.context}
                    </pre>
                  </div>
                ))}
              </div>
            ) : null,
          )
        )}
      </div>

      <div className="space-y-2">
        <p className="text-xs font-medium text-muted-foreground">Memory write decisions</p>
        {writeDecisionEvents.length === 0 ? (
          <p className="text-xs text-muted-foreground">No memory write decisions recorded for this scope yet.</p>
        ) : (
          <div className="space-y-2">
            {writeDecisionEvents.map((event, index) => (
              <div key={`${event.id ?? `${event.event_type}-${event.timestamp}`}-decision-${index}`} className="rounded-md border border-border px-3 py-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium capitalize">
                    {typeof event.payload?.operation === 'string' ? event.payload.operation : eventLabel(event.event_type)}
                  </span>
                  <StatusBadge status={event.status === 'ok' ? 'success' : event.status === 'error' ? 'failed' : 'info'} />
                </div>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  {formatDate(event.timestamp)}
                  {typeof event.payload?.dataset_name === 'string' && ` · ${event.payload.dataset_name}`}
                  {typeof event.payload?.reason === 'string' && ` · ${event.payload.reason}`}
                </p>
                {typeof event.payload?.summary === 'string' && (
                  <pre className="mt-2 max-h-32 overflow-y-auto whitespace-pre-wrap font-sans text-xs leading-relaxed text-foreground">
                    {event.payload.summary}
                  </pre>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-2">
        <p className="text-xs font-medium text-muted-foreground">Memory history</p>
        {historyEvents.length === 0 ? (
          <p className="text-xs text-muted-foreground">No memory audit events for this scope yet.</p>
        ) : (
          <div className="space-y-2">
            {historyEvents.map((event, index) => (
              <div key={`${event.id ?? `${event.event_type}-${event.timestamp}`}-${index}`} className="rounded-md border border-border px-3 py-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium capitalize">{eventLabel(event.event_type)}</span>
                  <StatusBadge status={event.status === 'ok' ? 'success' : event.status === 'error' ? 'failed' : 'info'} />
                </div>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  {formatDate(event.timestamp)}
                  {event.result_count != null && ` · recalled ${event.result_count}`}
                  {event.error && ` · ${event.error}`}
                  {typeof event.payload?.dataset_name === 'string' && ` · ${event.payload.dataset_name}`}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
