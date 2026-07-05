import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import type { AgentRunResult, ContextSource, PipelineNodeResult, RunStatus, MemoryEvent } from '@/types'

export interface InvestigateResponse {
  thread_id: string
  interrupted: boolean
  review_status?: string | null
  output?: Record<string, unknown> | null
  error?: string | null
  memory_context?: string | null
  memory_influence_summary?: string | null
  memory_events?: MemoryEvent[]
  context_sources?: ContextSource[]
}

export function adaptInvestigateResponse(
  agentId: AgentId,
  response: InvestigateResponse,
  latencyMs: number,
): AgentRunResult {
  const status: RunStatus = response.error
    ? 'failed'
    : response.interrupted
      ? 'interrupted'
      : 'completed'

  const perNodeLatency = Math.max(1, Math.floor(latencyMs / AGENTS[agentId].nodes.length))
  const nodes: PipelineNodeResult[] = AGENTS[agentId].nodes.map((node) => ({
    node,
    status,
    latency_ms: perNodeLatency,
    tools:
      node === 'assemble_evidence'
        ? AGENTS[agentId].tools
        : AGENTS[agentId].conceptualTools,
  }))

  return {
    agent_id: agentId,
    status,
    nodes,
    output: response.output ?? undefined,
    memory_context: response.memory_context ?? null,
    memory_influence_summary: response.memory_influence_summary ?? null,
    memory_events: response.memory_events ?? [],
    context_sources: response.context_sources ?? [],
  }
}
