import type { AgentId } from '@/lib/agentRegistry'
import type { RunResult } from '@/types'

/** Agent outputs are stored under numeric keys in `runResult.output`. */
export function getAgentOutput(
  runResult: RunResult | null | undefined,
  agentId: AgentId,
): Record<string, unknown> | undefined {
  if (!runResult) return undefined
  const nested = runResult.output?.[agentId] as Record<string, unknown> | undefined
  if (nested) return nested
  return runResult.agents.find((a) => a.agent_id === agentId)?.output
}
