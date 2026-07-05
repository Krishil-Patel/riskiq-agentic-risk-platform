import { useEffect, useRef, useState } from 'react'
import { Play } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { ScenarioPicker, SelectedScenarioDetail } from '@/components/flow/ScenarioPicker'
import { JourneyStepper } from '@/components/journey/JourneyStepper'
import { Alert } from '@/components/ui/Alert'
import { Chip } from '@/components/ui/Chip'
import { EmptyState } from '@/components/ui/EmptyState'
import { AgentFlowCanvas } from '@/components/flow/AgentFlowCanvas'
import { OperationsTraceDetailsPanel } from '@/components/labs/operations/OperationsTraceDetailsPanel'
import { useLabRunner, type LabCategory } from '@/hooks/useLabRunner'
import { useJourneyProgress } from '@/hooks/useJourneyProgress'
import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { AGENTS } from '@/lib/agentRegistry'
import type { BatchScenario, FeatureScenario, Scenario, ValidationScenario } from '@/data/scenarios'
import { NextStepNotice } from '@/components/journey/NextStepNotice'

interface OperationsAgentLabProps {
  category: 'batch' | 'feature' | 'validation'
  title: string
  subtitle: string
  agentId: 1 | 2 | 8
  routePath: string
  scenarioTrack: 'operations-batch' | 'operations-feature' | 'operations-validation'
  currentStepId: 'batch' | 'features' | 'validation'
  nextStep?: {
    label: string
    to: string
    description: string
    state: Record<string, unknown>
  }
}

function isScenarioOfCategory(
  scenario: Scenario | null,
  category: OperationsAgentLabProps['category'],
): scenario is BatchScenario | FeatureScenario | ValidationScenario {
  return Boolean(scenario && scenario.category === category)
}

function scenarioMeta(scenario: BatchScenario | FeatureScenario | ValidationScenario | null): Array<{ label: string; value: string }> {
  if (!scenario) return []
  if (scenario.category === 'batch') {
    return [{ label: 'Execution', value: scenario.executionId }]
  }
  if (scenario.category === 'feature') {
    return [
      { label: 'Feature set', value: scenario.featureSet },
      { label: 'Publication', value: scenario.publicationId },
    ]
  }
  return [
    { label: 'Model', value: scenario.modelVersion },
    { label: 'Experiment', value: scenario.experimentId },
  ]
}

function reviewLabel(agentId: 1 | 2 | 8): string {
  if (agentId === 1) return 'Ops review required'
  if (agentId === 2) return 'ML review required'
  return 'Model-risk review required'
}

export function OperationsAgentLab({
  category,
  title,
  subtitle,
  agentId,
  routePath,
  scenarioTrack,
  currentStepId,
  nextStep,
}: OperationsAgentLabProps) {
  const useMock = resolveUseMock()
  const { status } = useApiHealth(!useMock)
  const apiDisconnected = !useMock && status === 'disconnected'
  const lab = useLabRunner(category as LabCategory, apiDisconnected)
  const { runner, selectedId, journeyId, runDisabled: labRunDisabled, handleSelect, handleRun, handleReview } = lab
  const scenario = isScenarioOfCategory(runner.activeScenario, category) ? runner.activeScenario : null
  const agent = AGENTS[agentId]
  const completed = runner.phase === 'completed'
  const hasRun = completed || runner.phase === 'interrupted' || runner.phase === 'failed'
  const agentResult = runner.runResult?.agents.find((item) => item.agent_id === agentId)
  const [nextStepOpen, setNextStepOpen] = useState(false)
  const completedRef = useRef(false)
  const { journey, stepStatus } = useJourneyProgress({
    journeyId: journeyId ?? 'operations_mlops',
    scenarioId: selectedId,
    currentStepId,
    labPath: routePath,
    runnerPhase: runner.phase,
  })
  const currentStepBlocked = stepStatus[currentStepId] === 'blocked'
  const runDisabled = labRunDisabled || !scenario || currentStepBlocked

  useEffect(() => {
    if (completed && !completedRef.current && nextStep) {
      setNextStepOpen(true)
    }
    completedRef.current = completed
  }, [completed, nextStep])

  return (
    <div className="space-y-4">
      {nextStep && (
        <NextStepNotice
          open={nextStepOpen}
          onDismiss={() => setNextStepOpen(false)}
          title="Step complete"
          description={nextStep.description}
          ctaLabel={nextStep.label}
          to={nextStep.to}
          state={nextStep.state}
        />
      )}

      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        <p className="text-sm text-muted-foreground">{subtitle}</p>
      </div>

      {journey && (
        <JourneyStepper
          journey={journey}
          currentStepId={currentStepId}
          stepStatus={stepStatus}
          journeyId={journeyId ?? 'operations_mlops'}
        />
      )}

      {apiDisconnected && (
        <Alert variant="error">Backend unavailable. Update the connection mode in Settings.</Alert>
      )}

      {currentStepBlocked && (
        <Alert variant="warning">
          Complete the previous Batch/Model Readiness step before running this one.
        </Alert>
      )}

      {runner.phase === 'interrupted' && (
        <Alert variant="warning" title={reviewLabel(agentId)}>
          <div className="flex flex-wrap items-center gap-2">
            <span>{runner.reviewSubmitting ? 'Submitting review…' : runner.runResult?.review_status}</span>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('approve')}>
              {runner.reviewSubmitting ? 'Submitting…' : 'Approve'}
            </Button>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('reject')}>
              Reject
            </Button>
          </div>
        </Alert>
      )}

      <div className="grid items-stretch gap-4 xl:grid-cols-12">
        <Card className="h-full xl:col-span-3 xl:sticky xl:top-4">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Select Scenario</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 pt-0">
            <div className="max-h-[22rem] overflow-y-auto pr-1">
              <ScenarioPicker selectedId={selectedId} onSelect={handleSelect} track={scenarioTrack} showSelectedDetail={false} />
            </div>
            {scenario && <SelectedScenarioDetail scenario={scenario} />}
            <Button className="w-full" disabled={runDisabled} onClick={() => handleRun()}>
              <Play className="h-4 w-4" />
              {runner.phase === 'running' ? 'Running…' : `Run ${agent.shortName}`}
            </Button>
          </CardContent>
        </Card>

        <div className="min-w-0 space-y-4 xl:col-span-5 xl:flex xl:h-full xl:flex-col xl:gap-4 xl:space-y-0">
          <Card className="overflow-hidden border border-border p-2">
            <AgentFlowCanvas
              agentIds={scenario?.agents ?? [agentId]}
              agentStates={runner.agents}
              executionStages={scenario ? [scenario.agents] : undefined}
            />
          </Card>

          <Card className="xl:flex-1">
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Run Context</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 pt-0">
              {scenario ? (
                <>
                  <div className="flex flex-wrap gap-1.5">
                    <Chip label={agent.shortName} variant="template" />
                    <Chip label={scenario.trigger} variant="source" />
                  </div>
                  <p className="max-w-3xl text-sm leading-7 text-muted-foreground">{scenario.story}</p>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {scenarioMeta(scenario).map((item) => (
                      <div key={item.label} className="rounded-lg border border-border bg-muted/15 px-3 py-2.5">
                        <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                          {item.label}
                        </p>
                        <p className="mt-1 break-all font-mono text-xs text-foreground">{item.value}</p>
                      </div>
                    ))}
                  </div>
                  <div className="rounded-lg border border-border bg-muted/20 px-3 py-3">
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">Review gate</p>
                    <p className="mt-1 text-sm text-muted-foreground">{reviewLabel(agentId)}</p>
                  </div>
                </>
              ) : (
                <EmptyState title="No scenario selected" description="Choose an operations scenario to load context." />
              )}
            </CardContent>
          </Card>
        </div>

        <div className="min-w-0 xl:col-span-4 xl:h-full">
          <OperationsTraceDetailsPanel
            scenario={scenario}
            hasRun={hasRun}
            phase={runner.phase}
            output={agentResult?.output}
            apiCalls={runner.apiCalls}
            state={runner.runResult?.state}
            agentResults={runner.runResult?.agents}
          />
        </div>
      </div>
    </div>
  )
}

export function BatchControlLab() {
  return (
    <OperationsAgentLab
      category="batch"
      title="Batch Control Lab"
      subtitle="Batch/Model Readiness track — Batch Control triages failed data-quality batches for ops review."
      agentId={1}
      routePath="/labs/operations/batch"
      scenarioTrack="operations-batch"
      currentStepId="batch"
      nextStep={{
        label: 'Continue to feature analysis',
        to: '/labs/operations/features',
        description: 'Batch control is complete. Move to feature analysis to review the downstream publication before model validation.',
        state: {
          journeyId: 'operations_mlops',
          scenarioId: 'feature_publication_review',
          journeyStepId: 'features',
        },
      }}
    />
  )
}

export function FeatureAnalysisLab() {
  return (
    <OperationsAgentLab
      category="feature"
      title="Feature Analysis Lab"
      subtitle="Batch/Model Readiness track — Feature Analysis reviews drift and documentation for ML review."
      agentId={2}
      routePath="/labs/operations/features"
      scenarioTrack="operations-feature"
      currentStepId="features"
      nextStep={{
        label: 'Continue to model validation',
        to: '/labs/operations/validation',
        description: 'Feature analysis is complete. Continue into model validation with the connected candidate promotion scenario.',
        state: {
          journeyId: 'operations_mlops',
          scenarioId: 'candidate_model_validation',
          journeyStepId: 'validation',
        },
      }}
    />
  )
}

export function ModelValidationLab() {
  return (
    <OperationsAgentLab
      category="validation"
      title="Model Validation Lab"
      subtitle="Batch/Model Readiness track — Model Validation assembles the evidence pack before promotion."
      agentId={8}
      routePath="/labs/operations/validation"
      scenarioTrack="operations-validation"
      currentStepId="validation"
      nextStep={{
        label: 'Continue to investigation',
        to: '/labs/case-investigation',
        description: 'Model validation is complete. Continue into the linked fraud investigation and adjudication workflow.',
        state: {
          journeyId: 'fraud_case_lifecycle',
          scenarioId: 'tier3_velocity_spike',
          journeyStepId: 'investigate',
        },
      }}
    />
  )
}
