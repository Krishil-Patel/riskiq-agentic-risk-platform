import type { AgentId } from '@/lib/agentRegistry'
import { AGENTS } from '@/lib/agentRegistry'
import type { AgentFlowState, PipelineNodeResult } from '@/types'
import { PipelineStep } from '@/components/pipeline/PipelineStep'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { cn } from '@/lib/utils'

function agentDecisionSummary(agentId: AgentId, output?: Record<string, unknown>): string | undefined {
  if (!output) return undefined
  if (agentId === 7) {
    const hr = output.human_review_required
    return hr ? 'Escalate to Human Review — routing decision recorded' : 'Route to auto-close queue'
  }
  if (agentId === 3) return `Fraud score ${output.fraud_score ?? '—'} — advisory analysis complete`
  if (agentId === 4) return `Anomaly score ${output.anomaly_score ?? '—'} — peer comparison complete`
  return undefined
}

interface ExecutionPipelineProps {
  executionStages: AgentId[][]
  agentStates: AgentFlowState[]
}

export function ExecutionPipeline({ executionStages, agentStates }: ExecutionPipelineProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Fraud Detection Pipeline</CardTitle>
        <p className="text-sm text-muted-foreground">Workflow Coordination orchestrates Fraud Analysis and Anomaly Analysis, then communication follows after adjudication.</p>
      </CardHeader>
      <CardContent className="space-y-6">
        {executionStages.map((stage, stageIdx) => (
          <div key={stage.join('-')}>
            {(stage.length > 1 || executionStages.length > 1) && (
              <p className="mb-2 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                Stage {stageIdx + 1}{stage.length > 1 ? ' · Parallel' : ''}
              </p>
            )}
            <div className={cn('grid gap-4', stage.length > 1 && 'md:grid-cols-2 md:items-start')}>
              {stage.map((id) => {
                const state = agentStates.find((s) => s.agentId === id)
                const agent = AGENTS[id]
                const status =
                  state?.phase === 'active' ? 'running' : state?.phase === 'completed' ? 'completed' : state?.phase === 'failed' ? 'failed' : 'pending'
                const nodes: PipelineNodeResult[] =
                  state?.result?.nodes ??
                  agent.nodes.map((node, i) => ({
                    node,
                    status: status as PipelineNodeResult['status'],
                    latency_ms: 200 + i * 80,
                    tools: undefined,
                  }))

                return (
                  <PipelineStep
                    key={id}
                    agentId={id}
                    status={status}
                    nodes={nodes}
                    running={state?.phase === 'active'}
                    outputPreview={agentDecisionSummary(id, state?.result?.output as Record<string, unknown> | undefined)}
                  />
                )
              })}
            </div>
            {stageIdx < executionStages.length - 1 && (
              <div className="my-3 flex justify-center text-muted-foreground">↓</div>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

interface ExecutionTimelineProps {
  executionStages: AgentId[][]
  agentStates: AgentFlowState[]
  startedAt?: string
  apiLatencies?: Partial<Record<AgentId, number>>
}

export function ExecutionTimeline({ executionStages, agentStates, startedAt, apiLatencies }: ExecutionTimelineProps) {
  const base = startedAt ? new Date(startedAt).getTime() : null
  let offset = 0

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm">Execution Timeline</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {executionStages.map((stage, si) => (
            <div key={si}>
              {(stage.length > 1 || executionStages.length > 1) && (
                <p className="mb-2 text-center text-[10px] text-muted-foreground">
                  Stage {si + 1}{stage.length > 1 ? ' · Parallel' : ''}
                </p>
              )}
              <div className={cn('flex flex-wrap items-start justify-center gap-6', stage.length > 1 && 'md:justify-around')}>
                {stage.map((id) => {
                  const state = agentStates.find((s) => s.agentId === id)
                  const done = state?.phase === 'completed' || state?.phase === 'failed'
                  const active = state?.phase === 'active'
                  const latency = apiLatencies?.[id] ?? 1200
                  offset += latency
                  const ts = base ? new Date(base + offset) : null
                  const agent = AGENTS[id]

                  return (
                    <div key={id} className="flex min-w-[72px] flex-col items-center gap-1.5">
                      <div
                        className={cn(
                          'flex h-8 w-8 items-center justify-center rounded-full border-2 text-[10px] font-bold',
                          done && 'border-success bg-success/20 text-success',
                          active && 'border-info bg-info/20 text-info',
                          !done && !active && 'border-border bg-card text-muted-foreground',
                        )}
                      >
                        {id}
                      </div>
                      <span className="max-w-[80px] truncate text-center text-[9px] text-muted-foreground">{agent.shortName}</span>
                      {ts && (
                        <span className="text-[9px] text-muted-foreground">
                          {ts.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                        </span>
                      )}
                      <StatusBadge status={active ? 'running' : done ? 'completed' : 'pending'} className="shrink-0" />
                    </div>
                  )
                })}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
