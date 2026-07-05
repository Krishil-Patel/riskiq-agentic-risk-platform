import { Link } from 'react-router-dom'
import type { TestRunRecord } from '@/types'
import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { EmptyState } from '@/components/ui/EmptyState'
import { formatDate, formatLatency } from '@/lib/utils'
import { cn } from '@/lib/utils'

export function RecentRunsTable({ runs }: { runs: TestRunRecord[] }) {
  if (runs.length === 0) {
    return <EmptyState title="No recent executions" description="Run a scenario from a lab to populate execution history." />
  }

  return (
    <div className="h-full min-h-0 overflow-auto rounded-[1.2rem] border border-border/80 bg-muted/16">
      <table className="w-full text-left text-sm">
        <thead className="sticky top-0 border-b border-border bg-muted/45 text-muted-foreground">
          <tr>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Run ID</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Trigger</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Flow</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Status</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Latency</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Started</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Outcome</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Approval</th>
            <th className="px-4 py-3 font-medium uppercase tracking-[0.16em]">Actions</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr
              key={run.run_id}
              className={cn(
                'border-b border-border/50 transition-colors hover:bg-background/30',
                run.status === 'failed' && 'bg-destructive/5',
              )}
            >
              <td className="max-w-[120px] truncate px-4 py-3 align-top font-mono" title={run.run_id}>
                {run.run_id}
              </td>
              <td className="px-4 py-3 align-top capitalize">{run.trigger.replace(/_/g, ' ')}</td>
              <td className="min-w-[180px] px-4 py-3 align-top" title={run.agents.map((id) => AGENTS[id as AgentId]?.shortName ?? id).join(' -> ')}>
                <span className="flex flex-wrap items-center gap-1.5">
                  {run.agents.map((id, index) => {
                    const label = AGENTS[id as AgentId] ? `A${id}` : String(id)
                    const key = `${run.run_id}-${id}-${index}`
                    return (
                      <span key={key} className="inline-flex items-center gap-1.5 whitespace-nowrap">
                        <span className="rounded-full border border-border/70 bg-muted/24 px-2.5 py-1 font-mono text-xs">
                          {label}
                        </span>
                        {index < run.agents.length - 1 && <span className="text-muted-foreground">{'->'}</span>}
                      </span>
                    )
                  })}
                </span>
              </td>
              <td className="px-4 py-3 align-top"><StatusBadge status={run.status} /></td>
              <td className="whitespace-nowrap px-4 py-3 align-top">{formatLatency(run.latency_ms)}</td>
              <td className="whitespace-nowrap px-4 py-3 align-top">{formatDate(run.started_at)}</td>
              <td className="max-w-[200px] px-4 py-3 align-top text-muted-foreground">
                <span className="line-clamp-2" title={run.outcome}>{run.outcome}</span>
              </td>
              <td className="px-4 py-3 align-top">
                <StatusBadge status={run.approval_required ? 'pending' : 'completed'} />
              </td>
              <td className="px-4 py-3">
                <Link
                  to="/test-runs"
                  state={{ highlightRunId: run.run_id }}
                  className="text-primary hover:underline"
                >
                  View
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
