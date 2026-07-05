import { useEffect, useMemo, useState } from 'react'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { mockApi } from '@/lib/api/mockApi'
import { httpApi } from '@/lib/api/httpApi'
import { mockLogs } from '@/data/mockLogs'
import type { AuditLogEntry } from '@/types'
import { AGENTS, AGENT_IDS } from '@/lib/agentRegistry'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Chip } from '@/components/ui/Chip'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { formatDate, formatLatency } from '@/lib/utils'
import { LoadingState } from '@/components/ui/EmptyState'

type RunGroup = {
  runId: string
  startedAt: string
  status: string
  agents: number[]
  caseId?: string
  trigger?: string
  logs: AuditLogEntry[]
}

function summarizeRunStatus(logs: AuditLogEntry[]): string {
  const statuses = logs.map((log) => log.status)
  if (statuses.includes('failed')) return 'failed'
  if (statuses.includes('interrupted')) return 'interrupted'
  if (statuses.includes('running')) return 'running'
  if (statuses.includes('pending')) return 'pending'
  return 'completed'
}

function displayNode(log: AuditLogEntry): string {
  return log.node.replace(/_/g, ' ')
}

function agentName(agentId: number): string {
  return AGENTS[agentId as keyof typeof AGENTS]?.shortName ?? `Unknown Agent`
}

function runActorLabel(agentIds: number[]): string {
  const names = agentIds.map((id) => agentName(id))
  if (names.length === 0) return 'System activity'
  if (names.length === 1) return names[0]
  if (names.length === 2) return `${names[0]} + ${names[1]}`
  return `${names[0]} + ${names.length - 1} more`
}

export function LogsPage() {
  const [logs, setLogs] = useState<AuditLogEntry[]>([])
  const [agentFilter, setAgentFilter] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const api = resolveUseMock() ? mockApi : httpApi
    api.listLogs()
      .then((data) => setLogs(data.length > 0 ? data : mockLogs))
      .catch(() => setLogs(mockLogs))
      .finally(() => setLoading(false))
  }, [])

  const groupedRuns = useMemo<RunGroup[]>(() => {
    const filteredLogs = agentFilter ? logs.filter((log) => log.agent_id === agentFilter) : logs
    const groups = new Map<string, AuditLogEntry[]>()

    for (const log of filteredLogs) {
      const current = groups.get(log.run_id) ?? []
      current.push(log)
      groups.set(log.run_id, current)
    }

    return [...groups.entries()]
      .map(([runId, runLogs]) => {
        const sortedLogs = [...runLogs].sort((a, b) => a.timestamp.localeCompare(b.timestamp))
        const agentIds = [...new Set(sortedLogs.map((log) => log.agent_id))]
        return {
          runId,
          startedAt: sortedLogs[0]?.timestamp ?? '',
          status: summarizeRunStatus(sortedLogs),
          agents: agentIds,
          caseId: sortedLogs.find((log) => log.case_id)?.case_id,
          trigger: sortedLogs.find((log) => log.trigger)?.trigger,
          logs: sortedLogs,
        }
      })
      .sort((a, b) => b.startedAt.localeCompare(a.startedAt))
  }, [agentFilter, logs])

  if (loading) return <LoadingState message="Loading logs…" />

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Logs</h1>
        <p className="text-sm text-muted-foreground">Grouped by execution so each activity shows the responsible workflow, node sequence, and status.</p>
      </div>

      <div className="flex flex-wrap gap-1.5">
        <Chip label="All workflows" variant="default" selected={agentFilter === null} onClick={() => setAgentFilter(null)} />
        {AGENT_IDS.map((id) => (
          <Chip
            key={id}
            label={AGENTS[id].shortName}
            variant="default"
            selected={agentFilter === id}
            onClick={() => setAgentFilter(id)}
          />
        ))}
      </div>

      <div className="space-y-4">
        {groupedRuns.map((run) => (
          <Card key={run.runId}>
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-sm">{runActorLabel(run.agents)}</CardTitle>
                  <CardDescription className="mt-1">
                    {formatDate(run.startedAt)}
                    {run.caseId && ` · ${run.caseId}`}
                    {run.trigger && ` · ${run.trigger.replace(/_/g, ' ')}`}
                    {` · ${run.logs.length} step${run.logs.length === 1 ? '' : 's'}`}
                  </CardDescription>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={run.status} />
                  {run.agents.map((agentId) => (
                    <Chip key={`${run.runId}-${agentId}`} label={agentName(agentId)} variant="default" />
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-0">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-border bg-muted/30 text-muted-foreground">
                    <tr>
                      <th className="px-3 py-2 font-medium">Time</th>
                      <th className="px-3 py-2 font-medium">Agent</th>
                      <th className="px-3 py-2 font-medium">Node</th>
                      <th className="px-3 py-2 font-medium">Tool</th>
                      <th className="px-3 py-2 font-medium">Status</th>
                      <th className="px-3 py-2 font-medium">Latency</th>
                      <th className="px-3 py-2 font-medium">Input / Output</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.logs.map((log, index) => (
                      <tr key={`${run.runId}-${log.node}-${log.timestamp}-${index}`} className="border-b border-border/50 align-top">
                        <td className="px-3 py-2 whitespace-nowrap text-muted-foreground">{formatDate(log.timestamp)}</td>
                        <td className="px-3 py-2">{agentName(log.agent_id)}</td>
                        <td className="px-3 py-2 font-mono">{displayNode(log)}</td>
                        <td className="px-3 py-2 text-muted-foreground">{log.tool ?? '—'}</td>
                        <td className="px-3 py-2"><StatusBadge status={log.status} /></td>
                        <td className="px-3 py-2">{formatLatency(log.latency_ms)}</td>
                        <td className="px-3 py-2 text-muted-foreground">
                          {[log.input_ref, log.output_ref].filter(Boolean).join(' → ') || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
