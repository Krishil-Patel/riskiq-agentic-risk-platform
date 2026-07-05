import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/card'
import { InputTriggerPanel, FlowSummaryStrip } from '@/components/labs/case/InputTriggerPanel'
import { ExecutionPipeline, ExecutionTimeline } from '@/components/labs/case/ExecutionPipeline'
import { AgentFlowCanvas } from '@/components/flow/AgentFlowCanvas'
import { JourneyStepper } from '@/components/journey/JourneyStepper'
import { useLabRunner } from '@/hooks/useLabRunner'
import { useJourneyProgress } from '@/hooks/useJourneyProgress'
import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { getExecutionStages } from '@/data/scenarios'
import type { CaseScenario } from '@/data/scenarios'
import { getPostAdjudicationScenarioId } from '@/data/scenarios'
import { getAdjudicatedCaseId } from '@/lib/flow/journeyFlowSession'
import type { AgentId } from '@/lib/agentRegistry'
import { NextStepNotice } from '@/components/journey/NextStepNotice'
import { LoadingState } from '@/components/ui/EmptyState'

const TraceDetailsPanel = lazy(() =>
  import('@/components/labs/case/TraceDetailsPanel').then((module) => ({ default: module.TraceDetailsPanel })),
)

export function CaseInvestigationLab() {
  const useMock = resolveUseMock()
  const { status } = useApiHealth(!useMock)
  const apiDisconnected = !useMock && status === 'disconnected'
  const location = useLocation()
  const focusAgent = (location.state as { focusAgent?: AgentId } | null)?.focusAgent
  const agentRefs = useRef<Partial<Record<AgentId, HTMLDivElement | null>>>({})

  const lab = useLabRunner('case', apiDisconnected)
  const { runner, selectedId, journeyId, journeyStepId, adjudicationComplete, runDisabled, handleSelect, handleRun, handleReview } = lab
  const scenario = runner.activeScenario?.category === 'case' ? runner.activeScenario as CaseScenario : null
  const displayStages: AgentId[][] = scenario ? [[7], getExecutionStages(scenario)[0] ?? [3, 4]] : [[7], [3, 4]]
  const hasRun = runner.phase === 'completed' || runner.phase === 'interrupted' || runner.phase === 'failed'
  const [nextStepOpen, setNextStepOpen] = useState(false)
  const completedRef = useRef(false)
  const currentStepId = journeyStepId === 'communicate' ? 'communicate' : 'investigate'
  const { journey, stepStatus } = useJourneyProgress({
    journeyId: journeyId ?? 'fraud_case_lifecycle',
    scenarioId: selectedId,
    currentStepId,
    labPath: '/labs/case-investigation',
    runnerPhase: runner.phase,
    adjudicationComplete,
  })
  const nextScenarioId = getPostAdjudicationScenarioId(
    scenario?.caseId ?? (journeyId ? getAdjudicatedCaseId(journeyId) : null) ?? 'case_001',
  )

  const apiLatencies = runner.apiCalls.reduce<Partial<Record<AgentId, number>>>((acc, c) => {
    acc[c.agentId] = c.latencyMs
    return acc
  }, {})

  const workflowInfluenceSummary = useMemo(() => {
    const agent7 = runner.runResult?.agents.find((agent) => agent.agent_id === 7)
    if (agent7?.memory_influence_summary?.trim()) {
      return agent7.memory_influence_summary.trim()
    }
    const note = agent7?.output?.memory_influence_note
    return typeof note === 'string' && note.trim() ? note.trim() : null
  }, [runner.runResult?.agents])

  useEffect(() => {
    if (!focusAgent) return
    agentRefs.current[focusAgent]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [focusAgent, runner.activeScenario])

  useEffect(() => {
    const isComplete = adjudicationComplete && runner.phase === 'completed'
    if (isComplete && !completedRef.current) {
      setNextStepOpen(true)
    }
    completedRef.current = isComplete
  }, [adjudicationComplete, runner.phase])

  return (
    <div className="space-y-4">
      <NextStepNotice
        open={nextStepOpen}
        onDismiss={() => setNextStepOpen(false)}
        title="Investigation complete"
        description="Adjudication is approved. Continue to customer communication with the linked post-review draft."
        ctaLabel="Continue to customer communication"
        to="/labs/communication"
        state={{
          journeyId: journeyId ?? 'fraud_case_lifecycle',
          scenarioId: nextScenarioId,
          journeyStepId: 'communicate',
        }}
      />

      <div>
        <h1 className="text-2xl font-bold tracking-tight">Fraud Detection Lab</h1>
        <p className="text-sm text-muted-foreground">Investigation track — Fraud Analysis and Anomaly Analysis feed Workflow Coordination before optional Communication.</p>
      </div>

      <FlowSummaryStrip trigger={scenario?.trigger} />

      {journey && (
        <JourneyStepper
          journey={journey}
          currentStepId={currentStepId}
          stepStatus={stepStatus}
          journeyId={journeyId ?? 'fraud_case_lifecycle'}
        />
      )}

      {apiDisconnected && (
        <Alert variant="error">Backend unavailable. Update the connection mode in Settings.</Alert>
      )}

      {hasRun && workflowInfluenceSummary && (
        <Alert variant="info" title="Memory influenced workflow coordination">
          {workflowInfluenceSummary}
        </Alert>
      )}

      {runner.phase === 'interrupted' && (
        <Alert variant="warning" title="Human review required">
          <div className="flex flex-wrap items-center gap-2">
            <span>
              {runner.reviewSubmitting
                ? 'Submitting review… (Cognee remember runs in background)'
                : runner.runResult?.review_status}
            </span>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('approve')}>
              {runner.reviewSubmitting ? 'Submitting…' : 'Approve'}
            </Button>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('reject')}>
              Reject
            </Button>
          </div>
        </Alert>
      )}

      <div className="grid gap-4 xl:grid-cols-12">
        <div className="min-w-0 self-start xl:col-span-3">
          <InputTriggerPanel
            selectedId={selectedId}
            onSelect={handleSelect}
            onRun={handleRun}
            runDisabled={runDisabled}
            running={runner.phase === 'running'}
            scenario={scenario}
          />
        </div>
        <div className="min-w-0 space-y-4 xl:col-span-5">
          <Card className="overflow-hidden border border-border p-2">
            <AgentFlowCanvas
              agentIds={scenario?.agents ?? [3, 4, 7]}
              agentStates={runner.agents}
              executionStages={displayStages}
            />
          </Card>
          <div ref={(el) => { if (focusAgent) agentRefs.current[focusAgent] = el }}>
            <ExecutionPipeline executionStages={displayStages} agentStates={runner.agents} />
          </div>
          <ExecutionTimeline
            executionStages={displayStages}
            agentStates={runner.agents}
            startedAt={runner.runResult?.started_at}
            apiLatencies={apiLatencies}
          />
        </div>
        <div className="min-w-0 self-start xl:col-span-4">
          <Suspense fallback={<Card className="p-6"><LoadingState message="Loading trace details…" /></Card>}>
            <TraceDetailsPanel
              caseId={scenario?.caseId}
              hasRun={hasRun}
              phase={runner.phase}
              output={runner.runResult?.output}
              apiCalls={runner.apiCalls}
              state={runner.runResult?.state}
              agentResults={runner.runResult?.agents}
            />
          </Suspense>
        </div>
      </div>
    </div>
  )
}
