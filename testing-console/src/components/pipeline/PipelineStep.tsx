import type { AgentId } from '@/lib/agentRegistry'
import { AGENTS, AGENT_ACCENT_CLASSES } from '@/lib/agentRegistry'
import type { PipelineNodeResult, RunStatus } from '@/types'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn, formatLatency } from '@/lib/utils'
import { Loader2 } from 'lucide-react'

interface PipelineStepProps {
  agentId: AgentId
  status: RunStatus
  nodes: PipelineNodeResult[]
  outputPreview?: string
  running?: boolean
}

export function PipelineStep({ agentId, status, nodes, outputPreview, running }: PipelineStepProps) {
  const agent = AGENTS[agentId]
  return (
    <Card className={cn('overflow-hidden border-l-4', AGENT_ACCENT_CLASSES[agent.accent])}>
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <CardTitle className="text-sm leading-snug">{agent.label}</CardTitle>
          <div className="flex shrink-0 items-center gap-2">
            {running && <Loader2 className="h-3 w-3 animate-spin" />}
            <StatusBadge status={running ? 'running' : status} />
          </div>
        </div>
        {agent.disclaimer && <p className="text-[10px] leading-relaxed text-muted-foreground">{agent.disclaimer}</p>}
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-2">
          {nodes.map((n) => (
            <div key={n.node} className="flex flex-col gap-1 rounded-md bg-muted/40 px-3 py-2 text-xs sm:flex-row sm:items-center sm:justify-between">
              <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                <span className="break-all font-mono text-[11px]">{n.node}</span>
                {n.tools?.map((t) => (
                  <span key={t} className="shrink-0 rounded bg-card px-1.5 py-0.5 text-[10px] text-muted-foreground">
                    {t}
                  </span>
                ))}
              </div>
              <span className="shrink-0 text-muted-foreground">{formatLatency(n.latency_ms)}</span>
            </div>
          ))}
        </div>
        {outputPreview && (
          <div className="rounded-md border border-border bg-card/50 p-3 text-xs text-muted-foreground">{outputPreview}</div>
        )}
      </CardContent>
    </Card>
  )
}
