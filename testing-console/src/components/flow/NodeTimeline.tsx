import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import { cn } from '@/lib/utils'
import { Loader2 } from 'lucide-react'

interface NodeTimelineProps {
  agentId: AgentId
  currentNodeIndex: number
}

export function NodeTimeline({ agentId, currentNodeIndex }: NodeTimelineProps) {
  const agent = AGENTS[agentId]

  return (
    <div className="space-y-1">
      {agent.nodes.map((node, i) => {
        const isPast = i < currentNodeIndex
        const isCurrent = i === currentNodeIndex
        const tools =
          node === 'assemble_evidence' ? agent.tools : node === 'preflight' || node === 'refresh_upstream' ? agent.conceptualTools : undefined

        return (
          <div
            key={node}
            className={cn(
              'flex flex-col gap-1 rounded px-2 py-1 font-mono text-[10px] transition-colors sm:flex-row sm:items-center sm:justify-between',
              isPast && 'bg-success/10 text-success',
              isCurrent && 'bg-primary/15 text-primary',
              !isPast && !isCurrent && 'text-muted-foreground/50',
            )}
          >
            <div className="flex min-w-0 flex-wrap items-center gap-1.5">
              {isCurrent && <Loader2 className="h-3 w-3 shrink-0 animate-spin" />}
              <span className="break-all">{node}</span>
              {tools?.map((t) => (
                <span key={t} className="shrink-0 rounded bg-muted px-1 text-[9px]">
                  {t}
                </span>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}
