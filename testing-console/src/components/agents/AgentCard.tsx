import { AGENTS, AGENT_BORDER_IDLE, AGENT_CHIP_CLASSES } from '@/lib/agentRegistry'
import type { AgentId } from '@/lib/agentRegistry'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'

export function AgentCard({ agentId, description }: { agentId: AgentId; description?: string }) {
  const agent = AGENTS[agentId]
  return (
    <Card className={cn('border', AGENT_BORDER_IDLE[agent.accent])}>
      <CardContent className="p-4">
        <div className="flex items-center gap-2">
          <span className={cn('flex h-8 w-8 items-center justify-center rounded-lg text-xs font-bold', AGENT_CHIP_CLASSES[agent.accent])}>
            {agentId}
          </span>
          <div>
            <p className="text-sm font-semibold">{agent.shortName}</p>
            {description && <p className="text-xs text-muted-foreground">{description}</p>}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
