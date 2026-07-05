import { useMemo } from 'react'
import { useLocation } from 'react-router-dom'
import type { Journey, JourneyId, JourneyStepStatus } from '@/data/journeys'
import { getJourney, JOURNEYS } from '@/data/journeys'
import { getJourneyForScenario } from '@/data/scenarios'
import type { AdjudicationPreflight } from '@/hooks/useLabRunner'
import { getLabSnapshot } from '@/lib/flow/journeyFlowSession'

interface UseJourneyProgressOptions {
  journeyId?: JourneyId | null
  scenarioId?: string | null
  currentStepId: string
  labPath: string
  runnerPhase?: 'idle' | 'running' | 'completed' | 'interrupted' | 'failed'
  adjudicationComplete?: boolean
  adjudicationPreflight?: AdjudicationPreflight
}

function resolveJourneyId(
  explicitId: JourneyId | null | undefined,
  scenarioId: string | null | undefined,
  labPath: string,
): JourneyId | null {
  if (explicitId) return explicitId
  if (scenarioId) {
    const fromScenario = getJourneyForScenario(scenarioId)
    if (fromScenario) return fromScenario.id
  }
  if (labPath.includes('case-investigation') || labPath.includes('communication')) {
    return 'fraud_case_lifecycle'
  }
  if (labPath.includes('operations')) {
    return 'operations_mlops'
  }
  if (labPath.includes('forecast') || labPath.includes('reporting')) {
    return 'forecast_reporting'
  }
  return null
}

export function useJourneyProgress({
  journeyId: explicitJourneyId,
  scenarioId,
  currentStepId,
  labPath,
  runnerPhase,
  adjudicationComplete,
  adjudicationPreflight,
}: UseJourneyProgressOptions): {
  journey: Journey | null
  journeyId: JourneyId | null
  stepStatus: Record<string, JourneyStepStatus>
} {
  const location = useLocation()
  const stateJourneyId = (location.state as { journeyId?: JourneyId } | null)?.journeyId

  const journeyId = resolveJourneyId(explicitJourneyId ?? stateJourneyId, scenarioId, labPath)

  const journey = journeyId ? getJourney(journeyId) : null

  const stepStatus = useMemo(() => {
    if (!journey) return {}

    const status: Record<string, JourneyStepStatus> = {}
    const currentIndex = journey.steps.findIndex((s) => s.id === currentStepId)

    for (let i = 0; i < journey.steps.length; i++) {
      const step = journey.steps[i]
      if (journey.id === 'fraud_case_lifecycle') {
        if (step.id === 'investigate') {
          if (currentStepId === 'investigate') {
            status[step.id] =
              runnerPhase === 'completed' || runnerPhase === 'interrupted' ? 'complete' : 'active'
          } else if (
            currentStepId === 'communicate' ||
            adjudicationComplete ||
            adjudicationPreflight === 'approved' ||
            runnerPhase === 'completed' ||
            runnerPhase === 'interrupted'
          ) {
            status[step.id] = 'complete'
          } else if (runnerPhase === 'running') {
            status[step.id] = 'active'
          } else {
            status[step.id] = 'pending'
          }
        } else if (step.id === 'communicate') {
          if (currentStepId === 'communicate') {
            if (adjudicationPreflight === 'missing' || adjudicationPreflight === 'not_approved') {
              status[step.id] = 'blocked'
            } else if (runnerPhase === 'completed' || runnerPhase === 'interrupted') {
              status[step.id] = runnerPhase === 'completed' ? 'complete' : 'active'
            } else {
              status[step.id] = 'active'
            }
          } else {
            status[step.id] = adjudicationComplete ? 'pending' : 'blocked'
          }
        }
      } else if (journey.id === 'operations_mlops') {
        const batchSnapshot = getLabSnapshot(journey.id, 'batch')
        const featureSnapshot = getLabSnapshot(journey.id, 'feature')
        const batchComplete =
          batchSnapshot?.phase === 'completed' ||
          (currentStepId === 'batch' && runnerPhase === 'completed')
        const featureComplete =
          featureSnapshot?.phase === 'completed' ||
          (currentStepId === 'features' && runnerPhase === 'completed')

        if (step.id === 'batch') {
          if (currentStepId === 'batch') {
            status[step.id] = runnerPhase === 'completed' ? 'complete' : 'active'
          } else {
            status[step.id] = batchComplete ? 'complete' : 'pending'
          }
        } else if (step.id === 'features') {
          if (!batchComplete) {
            status[step.id] = currentStepId === 'features' ? 'blocked' : 'blocked'
          } else if (currentStepId === 'features') {
            status[step.id] = runnerPhase === 'completed' ? 'complete' : 'active'
          } else if (featureComplete) {
            status[step.id] = 'complete'
          } else {
            status[step.id] = 'pending'
          }
        } else if (step.id === 'validation') {
          if (!featureComplete) {
            status[step.id] = currentStepId === 'validation' ? 'blocked' : 'blocked'
          } else if (currentStepId === 'validation') {
            status[step.id] = runnerPhase === 'completed' ? 'complete' : 'active'
          } else {
            status[step.id] = 'pending'
          }
        }
      } else if (journey.id === 'forecast_reporting') {
        if (step.id === 'explain') {
          if (currentStepId === 'explain') {
            status[step.id] =
              runnerPhase === 'completed' || runnerPhase === 'interrupted' ? 'complete' : 'active'
          } else if (runnerPhase === 'completed' || runnerPhase === 'interrupted') {
            status[step.id] = 'complete'
          } else {
            status[step.id] = 'pending'
          }
        } else if (step.id === 'report') {
          const explanationDone = runnerPhase === 'completed' || runnerPhase === 'interrupted'
          if (currentStepId === 'report') {
            status[step.id] = explanationDone ? 'complete' : 'active'
          } else {
            status[step.id] = explanationDone ? 'pending' : 'blocked'
          }
        }
      }
    }

    for (const step of journey.steps) {
      if (!status[step.id]) {
        const idx = journey.steps.findIndex((s) => s.id === step.id)
        if (idx < currentIndex) status[step.id] = 'complete'
        else if (idx === currentIndex) status[step.id] = 'active'
        else status[step.id] = 'pending'
      }
    }

    return status
  }, [journey, currentStepId, runnerPhase, adjudicationComplete, adjudicationPreflight])

  return { journey, journeyId, stepStatus }
}

export { JOURNEYS }
