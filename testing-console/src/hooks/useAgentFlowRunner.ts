import { useCallback, useRef, useState } from 'react'
import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import type { AgentCallParams } from '@/lib/flow/agentEndpoints'
import { adaptInvestigateResponse } from '@/lib/flow/responseAdapter'
import {
  appendSessionRun,
  HISTORY_EVENT,
  patchSessionHistoryAfterReview,
} from '@/lib/flow/sessionHistory'
import { runAgentCall, submitReviewCall } from '@/lib/api/httpClient'
import { delay } from '@/lib/utils'
import type { Scenario } from '@/data/scenarios'
import { getExecutionStages } from '@/data/scenarios'
import type {
  AgentFlowState,
  AgentPhase,
  ApiCallLog,
  FlowPhase,
  ReviewRequest,
  RunResult,
  SessionRunRecord,
} from '@/types'
import type { LabRunnerSnapshot } from '@/lib/flow/journeyFlowSession'

function uid(): string {
  return Math.random().toString(36).slice(2, 10)
}

function initialAgentStates(agentIds: AgentId[]): AgentFlowState[] {
  return agentIds.map((agentId) => ({
    agentId,
    phase: 'pending' as AgentPhase,
    currentNodeIndex: -1,
  }))
}

function scenarioParams(scenario: Scenario, overrides?: Partial<AgentCallParams>): AgentCallParams {
  if (scenario.category === 'batch') {
    return { executionId: scenario.executionId, ...overrides }
  }
  if (scenario.category === 'feature') {
    return { featureSet: scenario.featureSet, publicationId: scenario.publicationId, ...overrides }
  }
  if (scenario.category === 'validation') {
    return { modelVersion: scenario.modelVersion, experimentId: scenario.experimentId, ...overrides }
  }
  if (scenario.category === 'case') {
    return { caseId: scenario.caseId, ...overrides }
  }
  if (scenario.category === 'forecast') {
    return { forecastRunId: scenario.forecastRunId, horizon: scenario.horizon, ...overrides }
  }
  return {
    caseId: scenario.caseId,
    commOptions: overrides?.commOptions ?? {
      channel: 'email',
      language: 'en',
    },
    ...overrides,
  }
}

function hitlAgentFor(scenario: Scenario): 1 | 2 | 5 | 6 | 7 | 8 | 9 | undefined {
  if (scenario.agents.includes(8)) return 8
  if (scenario.agents.includes(2)) return 2
  if (scenario.agents.includes(1)) return 1
  if (scenario.agents.includes(7)) return 7
  if (scenario.agents.includes(6)) return 6
  if (scenario.agents.includes(5)) return 5
  if (scenario.agents.includes(9)) return 9
  return undefined
}

function scenarioTrigger(scenario: Scenario): RunResult['trigger'] {
  if (
    scenario.category === 'batch' ||
    scenario.category === 'feature' ||
    scenario.category === 'validation' ||
    scenario.category === 'case'
  ) {
    return scenario.trigger
  }
  if (scenario.category === 'forecast') {
    return 'forecast_produced'
  }
  return 'case_adjudicated'
}

async function animateNodesWhileRunning(
  agentId: AgentId,
  onTick: (nodeIndex: number) => void,
  signal: { cancelled: boolean },
): Promise<void> {
  const nodes = AGENTS[agentId].nodes
  for (let i = 0; i < nodes.length; i++) {
    if (signal.cancelled) return
    onTick(i)
    await delay(350 + Math.random() * 250)
  }
}

export interface UseAgentFlowRunnerOptions {
  useMock: boolean
  mockRunAgent: (agentId: AgentId, params: AgentCallParams) => Promise<{ response: import('@/lib/flow/responseAdapter').InvestigateResponse; log: ApiCallLog }>
}

export interface RunFlowResult {
  status: FlowPhase
  error?: string
}

export interface ReviewSubmitResult {
  decision: ReviewRequest['decision']
  interrupted: boolean
  adjudicationApproved: boolean
  reviewStatus?: string
}

export function useAgentFlowRunner({ useMock, mockRunAgent }: UseAgentFlowRunnerOptions) {
  const [phase, setPhase] = useState<FlowPhase>('idle')
  const [agents, setAgents] = useState<AgentFlowState[]>([])
  const [apiCalls, setApiCalls] = useState<ApiCallLog[]>([])
  const [runResult, setRunResult] = useState<RunResult | null>(null)
  const [sessionHistory, setSessionHistory] = useState<SessionRunRecord[]>([])
  const [activeScenario, setActiveScenario] = useState<Scenario | null>(null)
  const [activeRunId, setActiveRunId] = useState<string | null>(null)
  const [lastThreadIds, setLastThreadIds] = useState<Partial<Record<AgentId, string>>>({})
  const [reviewSubmitting, setReviewSubmitting] = useState(false)
  const cancelRef = useRef({ cancelled: false })
  const reviewInFlightRef = useRef(false)

  const reset = useCallback((scenario: Scenario | null) => {
    cancelRef.current.cancelled = true
    cancelRef.current = { cancelled: false }
    setActiveScenario(scenario)
    setActiveRunId(null)
    setPhase('idle')
    setAgents(scenario ? initialAgentStates(scenario.agents) : [])
    setApiCalls([])
    setRunResult(null)
    setLastThreadIds({})
  }, [])

  const restoreSnapshot = useCallback((snapshot: LabRunnerSnapshot, scenario: Scenario | null) => {
    cancelRef.current.cancelled = false
    setActiveScenario(scenario)
    setActiveRunId(snapshot.activeRunId)
    setPhase(snapshot.phase)
    setAgents(snapshot.agents)
    setApiCalls(snapshot.apiCalls)
    setRunResult(snapshot.runResult)
    setLastThreadIds(snapshot.lastThreadIds)
  }, [])

  const getSnapshot = useCallback(
    (scenarioId: string | null, adjudicationComplete: boolean): LabRunnerSnapshot => ({
      scenarioId,
      phase,
      agents,
      apiCalls,
      runResult,
      lastThreadIds,
      activeRunId,
      adjudicationComplete,
    }),
    [activeRunId, agents, apiCalls, lastThreadIds, phase, runResult],
  )

  const updateAgent = useCallback((agentId: AgentId, patch: Partial<AgentFlowState>) => {
    setAgents((prev) => prev.map((a) => (a.agentId === agentId ? { ...a, ...patch } : a)))
  }, [])

  const runSingleAgent = useCallback(
    async (
      agentId: AgentId,
      params: AgentCallParams,
      executor: typeof runAgentCall,
      calls: ApiCallLog[],
      threadIds: Partial<Record<AgentId, string>>,
      agentResults: RunResult['agents'],
    ): Promise<{ ok: boolean; interrupted: boolean; reviewStatus?: string; error?: string }> => {
      updateAgent(agentId, { phase: 'active', currentNodeIndex: 0 })
      const nodeSignal = { cancelled: false }
      const nodeAnimation = animateNodesWhileRunning(agentId, (nodeIndex) => {
        updateAgent(agentId, { currentNodeIndex: nodeIndex })
      }, nodeSignal)

      try {
        const { response, log } = await executor(agentId, params)
        nodeSignal.cancelled = true
        await nodeAnimation

        calls.push(log)
        setApiCalls([...calls])
        threadIds[agentId] = response.thread_id
        setLastThreadIds({ ...threadIds })

        const adapted = adaptInvestigateResponse(agentId, response, log.latencyMs)
        agentResults.push(adapted)

        if (response.error) {
          updateAgent(agentId, {
            phase: 'failed',
            result: adapted,
            currentNodeIndex: AGENTS[agentId].nodes.length - 1,
            threadId: response.thread_id,
          })
          return { ok: false, interrupted: false, error: response.error }
        }

        if (response.interrupted) {
          updateAgent(agentId, {
            phase: 'completed',
            result: adapted,
            currentNodeIndex: AGENTS[agentId].nodes.length - 1,
            threadId: response.thread_id,
          })
          return { ok: true, interrupted: true, reviewStatus: response.review_status ?? undefined }
        }

        updateAgent(agentId, {
          phase: 'completed',
          result: adapted,
          currentNodeIndex: AGENTS[agentId].nodes.length - 1,
          threadId: response.thread_id,
        })
        return { ok: true, interrupted: false }
      } catch (err) {
        nodeSignal.cancelled = true
        const log = (err as { log?: ApiCallLog }).log
        if (log) {
          calls.push(log)
          setApiCalls([...calls])
        }
        updateAgent(agentId, { phase: 'failed', currentNodeIndex: AGENTS[agentId].nodes.length - 1 })
        return { ok: false, interrupted: false, error: err instanceof Error ? err.message : 'Run failed' }
      }
    },
    [updateAgent],
  )

  const run = useCallback(
    async (scenario: Scenario, overrides?: Partial<AgentCallParams>): Promise<RunFlowResult> => {
      cancelRef.current.cancelled = false
      setActiveScenario(scenario)
      setPhase('running')
      setAgents(initialAgentStates(scenario.agents))
      setApiCalls([])
      setRunResult(null)

      const params = scenarioParams(scenario, overrides)
      const stages = getExecutionStages(scenario)
      const startedAt = new Date().toISOString()
      const runId = `run_${uid()}`
      setActiveRunId(runId)
      const agentResults: RunResult['agents'] = []
      const calls: ApiCallLog[] = []
      const threadIds: Partial<Record<AgentId, string>> = {}
      let finalStatus: FlowPhase = 'completed'
      let interrupted = false
      let reviewStatus: string | undefined
      let runError: string | undefined
      const started = Date.now()
      const executor = useMock ? mockRunAgent : runAgentCall
      const hitlAgent = hitlAgentFor(scenario)

      for (const stage of stages) {
        if (cancelRef.current.cancelled) break

        if (stage.length > 1) {
          for (const agentId of stage) {
            updateAgent(agentId, { phase: 'active', currentNodeIndex: 0 })
          }

          const results = await Promise.all(
            stage.map((agentId) =>
              runSingleAgent(agentId, params, executor, calls, threadIds, agentResults),
            ),
          )

          const failed = results.find((r) => !r.ok)
          if (failed) {
            finalStatus = 'failed'
            runError = failed.error
            break
          }

          const hitl = results.find((r) => r.interrupted)
          if (hitl) {
            interrupted = true
            reviewStatus = hitl.reviewStatus
            finalStatus = 'interrupted'
            break
          }
        } else {
          const agentId = stage[0]
          const result = await runSingleAgent(agentId, params, executor, calls, threadIds, agentResults)
          if (!result.ok) {
            finalStatus = 'failed'
            runError = result.error
            break
          }
          if (result.interrupted) {
            interrupted = true
            reviewStatus = result.reviewStatus
            finalStatus = 'interrupted'
            break
          }
        }
      }

      setPhase(finalStatus)

      if (finalStatus === 'failed' && agentResults.length === 0) {
        const failResult: RunResult = {
          run_id: runId,
          thread_id: uid(),
          trigger: scenarioTrigger(scenario),
          status: 'failed',
          latency_ms: Date.now() - started,
          started_at: startedAt,
          agents: agentResults,
          error: runError,
        }
        setRunResult(failResult)
        return { status: 'failed', error: runError }
      }

      const result: RunResult = {
        run_id: runId,
        thread_id: threadIds[scenario.agents[scenario.agents.length - 1]] ?? uid(),
        trigger: scenarioTrigger(scenario),
        status: finalStatus === 'interrupted' ? 'interrupted' : finalStatus === 'failed' ? 'failed' : 'completed',
        latency_ms: Date.now() - started,
        started_at: startedAt,
        agents: agentResults,
        interrupted,
        review_status: reviewStatus,
        approval_required: interrupted,
        output: Object.fromEntries(agentResults.filter((a) => a.output).map((a) => [a.agent_id, a.output])),
        error: runError,
      }
      setRunResult(result)

      const finalAgents = agentResults.map((ar) => ({
        agentId: ar.agent_id,
        phase: (ar.status === 'failed' ? 'failed' : 'completed') as AgentPhase,
        currentNodeIndex: AGENTS[ar.agent_id].nodes.length - 1,
        result: ar,
        threadId: threadIds[ar.agent_id],
      }))

      const sessionRecord: SessionRunRecord = {
        id: runId,
        scenarioId: scenario.id,
        scenarioLabel: scenario.label,
        startedAt,
        completedAt: new Date().toISOString(),
        status: finalStatus,
        apiCalls: calls,
        agents: finalAgents,
        caseId: scenario.category === 'case' || scenario.category === 'communication' ? scenario.caseId : undefined,
        workflowThreadId: hitlAgent ? threadIds[hitlAgent] : undefined,
        workflowEntityId:
          scenario.category === 'batch'
            ? scenario.executionId
            : scenario.category === 'feature'
              ? scenario.featureSet
              : scenario.category === 'validation'
                ? scenario.modelVersion
                : scenario.category === 'forecast'
                  ? scenario.forecastRunId
                  : undefined,
        hitlAgentId: hitlAgent,
      }
      setSessionHistory((prev) => [sessionRecord, ...prev])
      appendSessionRun(sessionRecord)

      return { status: finalStatus, error: runError }
    },
    [mockRunAgent, runSingleAgent, useMock],
  )

  const submitReview = useCallback(
    async (agentId: 1 | 2 | 5 | 6 | 7 | 8 | 9, review: ReviewRequest): Promise<ReviewSubmitResult> => {
      if (!activeScenario) {
        throw new Error('No active scenario')
      }
      if (reviewInFlightRef.current) {
        throw new Error('Review already in progress')
      }
      reviewInFlightRef.current = true
      setReviewSubmitting(true)
      try {
      const params = scenarioParams(activeScenario)
      params.threadId = review.threadId
      const { response, log } = await submitReviewCall(agentId, params, review)

      if (response.error) {
        throw new Error(response.error)
      }

      setApiCalls((prev) => [log, ...prev])

      const adjudicationApproved =
        review.decision === 'approve' &&
        activeScenario.category === 'case' &&
        agentId === 7 &&
        !response.interrupted

      if (!response.interrupted) {
        setPhase('completed')
        setRunResult((prev) =>
          prev
            ? {
                ...prev,
                status: 'completed',
                interrupted: false,
                approval_required: false,
                review_status: response.review_status ?? prev.review_status,
                output: response.output
                  ? { ...prev.output, [agentId]: response.output }
                  : prev.output,
              }
            : prev,
        )
      }

      if (activeRunId) {
        const newStatus: FlowPhase = response.interrupted ? 'interrupted' : 'completed'
        const patched = patchSessionHistoryAfterReview(activeRunId, log, newStatus)
        if (patched) {
          setSessionHistory((prev) => prev.map((r) => (r.id === activeRunId ? patched : r)))
        }
      }

      return {
        decision: review.decision,
        interrupted: response.interrupted,
        adjudicationApproved,
        reviewStatus: response.review_status ?? undefined,
      }
      } finally {
        reviewInFlightRef.current = false
        setReviewSubmitting(false)
      }
    },
    [activeRunId, activeScenario],
  )

  return {
    phase,
    agents,
    apiCalls,
    runResult,
    sessionHistory,
    activeScenario,
    activeRunId,
    lastThreadIds,
    reviewSubmitting,
    reset,
    restoreSnapshot,
    getSnapshot,
    run,
    submitReview,
  }
}

export { HISTORY_EVENT }
