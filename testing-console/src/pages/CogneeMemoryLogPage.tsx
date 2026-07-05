import { useEffect, useMemo, useState } from 'react'
import { BrainCircuit, Database, History, LibraryBig } from 'lucide-react'
import { Chip } from '@/components/ui/Chip'
import { LoadingState } from '@/components/ui/EmptyState'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { AGENTS, AGENT_IDS } from '@/lib/agentRegistry'
import { fetchMemoryEvents, fetchMemoryStatus } from '@/lib/api/httpClient'
import { formatDate } from '@/lib/utils'
import type { MemoryEvent, MemoryStatus } from '@/types'

const mockMemoryStatus: MemoryStatus = {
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
}

const mockMemoryEvents: MemoryEvent[] = [
  {
    id: 'memory_recalled:case_001',
    timestamp: '2026-07-03T13:32:00Z',
    case_id: 'case_001',
    thread_id: 'thread_case_001',
    event_type: 'memory_recalled',
    status: 'ok',
    result_count: 2,
    payload: { operation: 'recalled', dataset_name: 'workflow_coordination', memory_type: 'episodic', agent_id: 7 },
  },
  {
    id: 'memory_improved:case_001',
    timestamp: '2026-07-03T13:33:00Z',
    case_id: 'case_001',
    thread_id: 'thread_case_001',
    event_type: 'memory_improved',
    status: 'ok',
    payload: {
      operation: 'improved',
      dataset_name: 'customer_communication',
      memory_type: 'episodic',
      agent_id: 6,
      summary: 'Condensed approved outreach into a reusable billing-resolution pattern.',
    },
  },
  {
    id: 'memory_remembered:case_001',
    timestamp: '2026-07-03T13:34:00Z',
    case_id: 'case_001',
    thread_id: 'thread_case_001',
    event_type: 'memory_remembered',
    status: 'ok',
    payload: { operation: 'remembered', dataset_name: 'customer_communication', memory_type: 'episodic', agent_id: 6 },
  },
  {
    id: 'memory_forgotten:case_019',
    timestamp: '2026-07-03T11:12:00Z',
    case_id: 'case_019',
    thread_id: 'thread_report_019',
    event_type: 'memory_forgotten',
    status: 'ok',
    payload: {
      operation: 'forgotten',
      dataset_name: 'reporting_narrative',
      memory_type: 'episodic',
      agent_id: 9,
      reason: 'superseded by later approved narrative',
    },
  },
]

function eventLabel(value: string): string {
  return value.replace(/_/g, ' ')
}

function eventStatus(event: MemoryEvent) {
  return event.status === 'ok' ? 'success' : event.status === 'error' ? 'failed' : 'info'
}

function formatMemoryLabel(value: string): string {
  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase())
}

function agentCoverageLabel(agentId: number): string {
  switch (agentId) {
    case 1:
      return 'Operational guidance'
    case 2:
      return 'Feature review'
    case 3:
      return 'Fraud investigation'
    case 4:
      return 'Anomaly investigation'
    case 5:
      return 'Forecast review'
    case 6:
      return 'Customer outreach'
    case 7:
      return 'Workflow coordination'
    case 8:
      return 'Validation review'
    case 9:
      return 'Reporting'
    default:
      return 'Workflow support'
  }
}

export function CogneeMemoryLogPage() {
  const useMock = resolveUseMock()
  const [loading, setLoading] = useState(true)
  const [status, setStatus] = useState<MemoryStatus | null>(null)
  const [events, setEvents] = useState<MemoryEvent[]>([])
  const [memoryTypeFilter, setMemoryTypeFilter] = useState<'all' | 'episodic' | 'reference'>('all')

  useEffect(() => {
    if (useMock) {
      setStatus(mockMemoryStatus)
      setEvents(mockMemoryEvents)
      setLoading(false)
      return
    }

    Promise.all([fetchMemoryStatus(), fetchMemoryEvents(undefined, 50)])
      .then(([memoryStatus, memoryEvents]) => {
        setStatus(memoryStatus)
        setEvents(memoryEvents)
      })
      .catch(() => {
        setStatus(null)
        setEvents([])
      })
      .finally(() => setLoading(false))
  }, [useMock])

  const datasetDetails = useMemo(() => Object.values(status?.dataset_details ?? {}), [status])
  const coveredAgents = useMemo(
    () => [...new Set(datasetDetails.flatMap((item) => item.agents))].sort((a, b) => a - b),
    [datasetDetails],
  )

  const filteredEvents = useMemo(() => {
    if (memoryTypeFilter === 'all') return events
    return events.filter((event) => event.payload?.memory_type === memoryTypeFilter)
  }, [events, memoryTypeFilter])

  const sortedEvents = useMemo(
    () => [...filteredEvents].sort((a, b) => b.timestamp.localeCompare(a.timestamp)),
    [filteredEvents],
  )

  const episodicCount = datasetDetails.filter((item) => item.memory_type === 'episodic').length
  const referenceCount = datasetDetails.filter((item) => item.memory_type === 'reference').length
  const episodicAgentCount = useMemo(
    () => new Set(datasetDetails.filter((item) => item.memory_type === 'episodic').flatMap((item) => item.agents)).size,
    [datasetDetails],
  )
  const referenceAgentCount = useMemo(
    () => new Set(datasetDetails.filter((item) => item.memory_type === 'reference').flatMap((item) => item.agents)).size,
    [datasetDetails],
  )
  const agentCoverageRows = useMemo(
    () =>
      AGENT_IDS.map((agentId) => {
        const datasetsForAgent = datasetDetails.filter((item) => item.agents.includes(agentId))
        const episodic = datasetsForAgent.some((item) => item.memory_type === 'episodic')
        const reference = datasetsForAgent.some((item) => item.memory_type === 'reference')
        return {
          agentId,
          coverage: agentCoverageLabel(agentId),
          episodic,
          reference,
        }
      }),
    [datasetDetails],
  )

  if (loading) return <LoadingState message="Loading Cognee memory…" />

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Cognee Memory</h1>
        <p className="text-sm text-muted-foreground">Lifecycle activity and memory coverage across all nine agents.</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardDescription>Memory status</CardDescription>
            <CardTitle className="flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-primary" />
              {status?.enabled ? 'Enabled' : 'Unavailable'}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 pt-0 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Memory window</span>
              <span className="font-medium">{status?.recall_top_k ?? 0} items</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Context limit</span>
              <span className="font-medium">{status?.memory_context_max_chars ?? 0} chars</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Memory groups</span>
              <span className="font-medium">{episodicCount + referenceCount}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>Agent coverage</CardDescription>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-primary" />
              {coveredAgents.length} of 9 agents
            </CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-3 gap-3 pt-0 text-sm">
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">Agents with episodic</p>
              <p className="mt-1 text-lg font-semibold">{episodicAgentCount}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">Agents with reference</p>
              <p className="mt-1 text-lg font-semibold">{referenceAgentCount}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">Cognee datasets</p>
              <p className="mt-1 text-lg font-semibold">{episodicCount + referenceCount}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>Lifecycle activity</CardDescription>
            <CardTitle className="flex items-center gap-2">
              <History className="h-4 w-4 text-primary" />
              {events.length} recent events
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 pt-0">
            <div className="flex flex-wrap gap-1.5">
              <Chip label="All events" variant="default" selected={memoryTypeFilter === 'all'} onClick={() => setMemoryTypeFilter('all')} />
              <Chip label="Episodic" variant="source" selected={memoryTypeFilter === 'episodic'} onClick={() => setMemoryTypeFilter('episodic')} />
              <Chip label="Reference" variant="template" selected={memoryTypeFilter === 'reference'} onClick={() => setMemoryTypeFilter('reference')} />
            </div>
            <p className="text-xs text-muted-foreground">Lifecycle rows track recall, improve, remember, and forget operations from Cognee-backed retrieval.</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Agent coverage matrix</CardTitle>
          <CardDescription>Agent-centric coverage for prior memory and reference guidance.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border bg-muted/30 text-muted-foreground">
                <tr>
                  <th className="px-3 py-2 font-medium">Agent</th>
                  <th className="px-3 py-2 font-medium">Coverage</th>
                  <th className="px-3 py-2 font-medium">Prior memory</th>
                  <th className="px-3 py-2 font-medium">Reference guidance</th>
                </tr>
              </thead>
              <tbody>
                {agentCoverageRows.map((row) => (
                  <tr key={row.agentId} className="border-b border-border/50">
                    <td className="px-3 py-2 font-medium">{AGENTS[row.agentId].shortName}</td>
                    <td className="px-3 py-2 text-muted-foreground">{row.coverage}</td>
                    <td className="px-3 py-2">
                      <StatusBadge status={row.episodic ? 'success' : 'queued'} />
                    </td>
                    <td className="px-3 py-2">
                      <StatusBadge status={row.reference ? 'success' : 'queued'} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Cognee-backed datasets by role</CardTitle>
          <CardDescription>Every listed memory group is mapped to one or more agents.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border bg-muted/30 text-muted-foreground">
                <tr>
                  <th className="px-3 py-2 font-medium">Dataset</th>
                  <th className="px-3 py-2 font-medium">Type</th>
                  <th className="px-3 py-2 font-medium">Agents</th>
                  <th className="px-3 py-2 font-medium">Availability</th>
                </tr>
              </thead>
              <tbody>
                {datasetDetails.map((dataset) => (
                  <tr key={dataset.name} className="border-b border-border/50">
                    <td className="px-3 py-2 font-medium">{formatMemoryLabel(dataset.name)}</td>
                    <td className="px-3 py-2">
                      <Chip label={dataset.memory_type} variant={dataset.memory_type === 'episodic' ? 'source' : 'template'} />
                    </td>
                    <td className="px-3 py-2 text-muted-foreground">
                      {dataset.agents.map((id) => AGENTS[id]?.shortName ?? `Agent ${id}`).join(', ')}
                    </td>
                    <td className="px-3 py-2">
                      <span className="text-muted-foreground">{dataset.writable ? 'Updates over time' : 'Read only'}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <LibraryBig className="h-4 w-4 text-primary" />
            Lifecycle log
          </CardTitle>
          <CardDescription>Structured Cognee events in reverse chronological order across recall, improve, remember, and forget.</CardDescription>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border bg-muted/30 text-muted-foreground">
                <tr>
                  <th className="px-3 py-2 font-medium">Time</th>
                  <th className="px-3 py-2 font-medium">Operation</th>
                  <th className="px-3 py-2 font-medium">Dataset</th>
                  <th className="px-3 py-2 font-medium">Agent</th>
                  <th className="px-3 py-2 font-medium">Result</th>
                  <th className="px-3 py-2 font-medium">Detail</th>
                </tr>
              </thead>
              <tbody>
                {sortedEvents.map((event) => {
                  const operation = typeof event.payload?.operation === 'string' ? event.payload.operation : event.event_type
                  const datasetName = typeof event.payload?.dataset_name === 'string' ? formatMemoryLabel(event.payload.dataset_name) : '—'
                  const agentId = typeof event.payload?.agent_id === 'number' ? event.payload.agent_id : null
                  const agentLabel =
                    agentId && agentId in AGENTS ? AGENTS[agentId as keyof typeof AGENTS].shortName : agentId ? `Agent ${agentId}` : 'System'
                  const detail =
                    typeof event.payload?.reason === 'string'
                      ? event.payload.reason
                      : typeof event.payload?.summary === 'string'
                        ? event.payload.summary
                        : event.result_count != null
                          ? `recalled ${event.result_count}`
                          : event.error ?? '—'

                  return (
                    <tr key={event.id} className="border-b border-border/50 align-top">
                      <td className="px-3 py-2 whitespace-nowrap text-muted-foreground">{formatDate(event.timestamp)}</td>
                      <td className="px-3 py-2 font-medium capitalize">{eventLabel(operation)}</td>
                      <td className="px-3 py-2 font-mono text-[11px]">{datasetName}</td>
                      <td className="px-3 py-2 text-muted-foreground">{agentLabel}</td>
                      <td className="px-3 py-2"><StatusBadge status={eventStatus(event)} /></td>
                      <td className="px-3 py-2 text-muted-foreground">{detail}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
