import {
  AGENTS,
  AGENT_BADGE_CLASSES,
  AGENT_BG_ACTIVE,
  AGENT_BG_COMPLETED,
  AGENT_BORDER_ACTIVE,
  AGENT_BORDER_COMPLETED,
  AGENT_BORDER_IDLE,
  AGENT_GLOW_CSS,
} from '@/lib/agentRegistry'
import type { AgentFlowState, AgentId } from '@/types'
import { cn } from '@/lib/utils'
import { Check } from 'lucide-react'
import { NodeTimeline } from './NodeTimeline'

interface AgentFlowCanvasProps {
  agentIds: AgentId[]
  agentStates: AgentFlowState[]
  executionStages?: AgentId[][]
}

function AgentFlowCard({
  agentId,
  state,
}: {
  agentId: AgentId
  state?: AgentFlowState
}) {
  const agent = AGENTS[agentId]
  const phase = state?.phase ?? 'pending'
  const isActive = phase === 'active'

  return (
    <div
      className={cn(
        'overflow-hidden rounded-xl border p-3 transition-all duration-300',
        phase === 'pending' && ['border-border bg-muted/20 opacity-60', AGENT_BORDER_IDLE[agent.accent]],
        phase === 'active' && ['agent-active', AGENT_BORDER_ACTIVE[agent.accent], AGENT_BG_ACTIVE[agent.accent]],
        phase === 'completed' && [AGENT_BORDER_COMPLETED[agent.accent], AGENT_BG_COMPLETED[agent.accent]],
        phase === 'failed' && 'border-destructive bg-destructive/10',
      )}
      style={isActive ? ({ '--agent-glow': AGENT_GLOW_CSS[agent.accent] } as React.CSSProperties) : undefined}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className={cn(
              'flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold',
              AGENT_BADGE_CLASSES[agent.accent],
            )}
          >
            {agentId}
          </span>
          <div className="min-w-0">
            <p className="truncate text-xs font-semibold">{agent.shortName}</p>
            <p className="text-[10px] capitalize text-muted-foreground">{phase}</p>
          </div>
        </div>
        {phase === 'completed' && <Check className="h-4 w-4 shrink-0 text-success" />}
      </div>
      {isActive && state && (
        <div className="mt-2 max-h-36 overflow-y-auto border-t border-border/50 pt-2">
          <NodeTimeline agentId={agentId} currentNodeIndex={state.currentNodeIndex} />
        </div>
      )}
      {phase === 'completed' && state?.result?.output && !isActive && (
        <p className="mt-2 line-clamp-2 text-[10px] leading-relaxed text-muted-foreground">
          {typeof state.result.output.human_review_required === 'boolean'
            ? state.result.output.human_review_required
              ? 'Human review required'
              : 'Auto-close recommended'
            : 'Analysis complete'}
        </p>
      )}
    </div>
  )
}

function ForkJoinConnector() {
  return (
    <div className="flex flex-col items-center py-1" aria-hidden>
      <div className="flex w-full max-w-[200px] justify-between px-[25%]">
        <div className="h-4 w-px bg-border" />
        <div className="h-4 w-px bg-border" />
      </div>
      <div className="h-px w-full max-w-[120px] bg-border" />
      <div className="h-4 w-px bg-border" />
    </div>
  )
}

function SplitForkConnector() {
  return (
    <div className="flex flex-col items-center py-1" aria-hidden>
      <div className="h-4 w-px bg-border" />
      <div className="h-px w-full max-w-[120px] bg-border" />
      <div className="flex w-full max-w-[200px] justify-between px-[25%]">
        <div className="h-4 w-px bg-border" />
        <div className="h-4 w-px bg-border" />
      </div>
    </div>
  )
}

function ForkJoinLayout({
  stages,
  agentStates,
}: {
  stages: AgentId[][]
  agentStates: AgentFlowState[]
}) {
  const [parallelStage, sequentialStage] = stages
  const downstream = sequentialStage?.[0]

  return (
    <div className="w-full space-y-1 overflow-hidden">
      <div className="grid grid-cols-2 gap-2">
        {parallelStage.map((id) => (
          <AgentFlowCard key={id} agentId={id} state={agentStates.find((a) => a.agentId === id)} />
        ))}
      </div>
      {downstream && (
        <>
          <ForkJoinConnector />
          <AgentFlowCard agentId={downstream} state={agentStates.find((a) => a.agentId === downstream)} />
        </>
      )}
    </div>
  )
}

function SplitForkLayout({
  stages,
  agentStates,
}: {
  stages: AgentId[][]
  agentStates: AgentFlowState[]
}) {
  const [upstreamStage, parallelStage] = stages
  const upstream = upstreamStage?.[0]

  return (
    <div className="w-full space-y-1 overflow-hidden">
      {upstream && <AgentFlowCard agentId={upstream} state={agentStates.find((a) => a.agentId === upstream)} />}
      {parallelStage.length > 0 && (
        <>
          <SplitForkConnector />
          <div className="grid grid-cols-2 gap-2">
            {parallelStage.map((id) => (
              <AgentFlowCard key={id} agentId={id} state={agentStates.find((a) => a.agentId === id)} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}

function LinearLayout({
  agentIds,
  agentStates,
}: {
  agentIds: AgentId[]
  agentStates: AgentFlowState[]
}) {
  return (
    <div className="mx-auto w-full max-w-sm space-y-3">
      {agentIds.map((id) => (
        <AgentFlowCard key={id} agentId={id} state={agentStates.find((a) => a.agentId === id)} />
      ))}
    </div>
  )
}

export function AgentFlowCanvas({ agentIds, agentStates, executionStages }: AgentFlowCanvasProps) {
  if (agentIds.length === 0) {
    return (
      <div className="flex min-h-[240px] items-center justify-center rounded-xl border border-dashed border-border bg-muted/20 p-6 text-center">
        <p className="text-sm text-muted-foreground">Select a scenario to see the agent flow</p>
      </div>
    )
  }

  const stages = executionStages ?? [agentIds]
  const isForkJoin = stages.length === 2 && stages[0].length > 1
  const isSplitFork = stages.length === 2 && stages[0].length === 1 && stages[1].length > 1

  return (
    <div className="min-h-[200px] w-full overflow-hidden rounded-lg border border-border bg-muted/10 p-2">
      {isForkJoin ? (
        <ForkJoinLayout stages={stages} agentStates={agentStates} />
      ) : isSplitFork ? (
        <SplitForkLayout stages={stages} agentStates={agentStates} />
      ) : (
        <LinearLayout agentIds={agentIds} agentStates={agentStates} />
      )}
    </div>
  )
}
