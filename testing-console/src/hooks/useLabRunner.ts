import { useMemo, useState, useEffect, useCallback, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import type { CommunicationScenario, Scenario } from '@/data/scenarios'
import { getScenario, resolveCommunicationScenarioId } from '@/data/scenarios'
import type { JourneyId } from '@/data/journeys'
import { useAgentFlowRunner } from '@/hooks/useAgentFlowRunner'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { fetchAdjudication } from '@/lib/api/httpClient'
import { mockRunAgent } from '@/lib/api/mockRunAgent'
import {
  getAdjudicatedCaseId,
  getLabSnapshot,
  saveLabSnapshot,
  setAdjudicatedCaseId,
  clearAdjudicatedCaseId,
  type JourneyLabKey,
} from '@/lib/flow/journeyFlowSession'
import type { AdjudicationStatus, CommOptions } from '@/types'

export type LabCategory = 'batch' | 'feature' | 'validation' | 'case' | 'forecast' | 'communication'
export type AdjudicationPreflight = 'idle' | 'loading' | 'approved' | 'missing' | 'not_approved' | 'error'

type LocationJourneyState = {
  journeyId?: JourneyId
  scenarioId?: string
  journeyStepId?: string
}

function resolveJourneyId(
  explicit: JourneyId | null,
  locationState: LocationJourneyState | null,
  category: LabCategory,
): JourneyId | null {
  if (explicit) return explicit
  if (locationState?.journeyId) return locationState.journeyId
  if (category === 'batch' || category === 'feature' || category === 'validation') return 'operations_mlops'
  if (category === 'case' || category === 'communication') return 'fraud_case_lifecycle'
  if (category === 'forecast') return 'forecast_reporting'
  return null
}

function tryRestoreSnapshot(
  journeyId: JourneyId,
  category: JourneyLabKey,
  runner: ReturnType<typeof useAgentFlowRunner>,
  setSelectedId: (id: string) => void,
  setAdjudicationComplete: (v: boolean) => void,
): boolean {
  const snapshot = getLabSnapshot(journeyId, category)
  if (!snapshot || snapshot.phase === 'idle') return false

  const scenario = snapshot.scenarioId ? getScenario(snapshot.scenarioId) : null
  if (!scenario) return false

  runner.restoreSnapshot(snapshot, scenario)
  setSelectedId(scenario.id)
  setAdjudicationComplete(snapshot.adjudicationComplete)
  return true
}

export function useLabRunner(category: LabCategory, apiDisconnected = false) {
  const useMock = resolveUseMock()
  const navigate = useNavigate()
  const runner = useAgentFlowRunner(
    useMemo(() => ({ useMock, mockRunAgent }), [useMock]),
  )

  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [adjudicationComplete, setAdjudicationComplete] = useState(false)
  const [adjudicationPreflight, setAdjudicationPreflight] = useState<AdjudicationPreflight>('idle')
  const [adjudicationInfo, setAdjudicationInfo] = useState<AdjudicationStatus | null>(null)
  const location = useLocation()
  const locationState = location.state as LocationJourneyState | null
  const journeyId = resolveJourneyId(null, locationState, category)
  const restoredRef = useRef(false)

  useEffect(() => {
    if (!journeyId || restoredRef.current) return
    restoredRef.current = true
    tryRestoreSnapshot(journeyId, category, runner, setSelectedId, setAdjudicationComplete)
  }, [category, journeyId, runner.restoreSnapshot])

  useEffect(() => {
    if (!journeyId || category !== 'communication') return
    const caseSnapshot = getLabSnapshot(journeyId, 'case')
    if (caseSnapshot?.adjudicationComplete || getAdjudicatedCaseId(journeyId)) {
      setAdjudicationComplete(true)
    }
  }, [category, journeyId])

  useEffect(() => {
    if (category !== 'communication' || runner.phase !== 'completed') return
    setAdjudicationComplete(true)
  }, [category, runner.phase])

  useEffect(() => {
    const requestedScenarioId = locationState?.scenarioId
    if (!requestedScenarioId && category !== 'communication') return

    const resolvedId =
      category === 'communication'
        ? resolveCommunicationScenarioId(
            requestedScenarioId,
            journeyId ? getAdjudicatedCaseId(journeyId) : null,
          )
        : requestedScenarioId

    if (!resolvedId) return

    const scenario = getScenario(resolvedId)
    if (!scenario) return

    if (runner.activeScenario?.id === resolvedId && runner.phase !== 'idle') {
      setSelectedId(resolvedId)
      return
    }

    if (journeyId) {
      const snapshot = getLabSnapshot(journeyId, category)
      if (snapshot?.scenarioId === resolvedId && snapshot.phase !== 'idle') {
        runner.restoreSnapshot(snapshot, scenario)
        setSelectedId(resolvedId)
        setAdjudicationComplete(snapshot.adjudicationComplete)
        return
      }
    }

    setSelectedId(scenario.id)
    if (category === 'case') {
      setAdjudicationComplete(false)
    }
    runner.reset(scenario)
  }, [
    category,
    journeyId,
    locationState?.scenarioId,
    runner.activeScenario?.id,
    runner.phase,
    runner.reset,
    runner.restoreSnapshot,
  ])

  useEffect(() => {
    if (!journeyId) return
    if (runner.phase === 'idle' && !runner.runResult) return

    saveLabSnapshot(
      journeyId,
      category,
      runner.getSnapshot(selectedId, adjudicationComplete),
    )
  }, [
    adjudicationComplete,
    category,
    journeyId,
    runner.activeRunId,
    runner.agents,
    runner.apiCalls,
    runner.getSnapshot,
    runner.lastThreadIds,
    runner.phase,
    runner.runResult,
    selectedId,
  ])

  useEffect(() => {
    if (category !== 'communication') {
      setAdjudicationPreflight('idle')
      setAdjudicationInfo(null)
      return
    }
    const scenario = runner.activeScenario
    if (!scenario || scenario.category !== 'communication') {
      setAdjudicationPreflight('idle')
      return
    }
    if (useMock || apiDisconnected) {
      setAdjudicationPreflight('approved')
      return
    }

    let cancelled = false
    setAdjudicationPreflight('loading')
    fetchAdjudication(scenario.caseId)
      .then((data) => {
        if (cancelled) return
        setAdjudicationInfo(data)
        if (data.approved) setAdjudicationPreflight('approved')
        else if (!data.review_status) setAdjudicationPreflight('missing')
        else setAdjudicationPreflight('not_approved')
      })
      .catch(() => {
        if (!cancelled) setAdjudicationPreflight('error')
      })
    return () => { cancelled = true }
  }, [apiDisconnected, category, runner.activeScenario, useMock])

  const handleSelect = useCallback((scenario: Scenario) => {
    setSelectedId(scenario.id)
    setAdjudicationComplete(false)
    if (journeyId && scenario.category === 'case') {
      clearAdjudicatedCaseId(journeyId)
    }
    runner.reset(scenario)
    if (journeyId) {
      saveLabSnapshot(journeyId, category, {
        scenarioId: scenario.id,
        phase: 'idle',
        agents: scenario.agents.map((agentId) => ({
          agentId,
          phase: 'pending' as const,
          currentNodeIndex: -1,
        })),
        apiCalls: [],
        runResult: null,
        lastThreadIds: {},
        activeRunId: null,
        adjudicationComplete: false,
      })
    }
  }, [category, journeyId, runner])

  const handleRun = useCallback(async (runOverrides?: { commOptions?: CommOptions }) => {
    if (!runner.activeScenario) return
    if (apiDisconnected && !useMock) {
      toast.error('Backend unavailable — update the connection mode in Settings')
      return
    }
    if (category === 'communication' && !useMock && adjudicationPreflight !== 'approved' && adjudicationPreflight !== 'idle') {
      toast.error('Case adjudication must be approved before running customer communication')
      return
    }
    try {
      const result = await runner.run(runner.activeScenario, runOverrides)
      if (result.status === 'completed' || result.status === 'interrupted') {
        toast.success(result.status === 'interrupted' ? 'Flow interrupted — review required' : 'Flow completed')
      } else if (result.status === 'failed') {
        toast.error(result.error ?? 'Run failed')
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Run failed')
    }
  }, [apiDisconnected, adjudicationPreflight, category, runner, useMock])

  const handleReview = useCallback(async (decision: 'approve' | 'reject' | 'inconclusive' | 'revise') => {
    if (!runner.activeScenario || runner.phase !== 'interrupted' || runner.reviewSubmitting) return
    const hitlAgent = runner.activeScenario.agents.find((id) => id === 1 || id === 2 || id === 5 || id === 6 || id === 7 || id === 8 || id === 9) as 1 | 2 | 5 | 6 | 7 | 8 | 9 | undefined
    if (!hitlAgent) return
    const threadId = runner.lastThreadIds[hitlAgent]
    if (!threadId) return
    try {
      const result = await runner.submitReview(hitlAgent, { threadId, decision })
      if (result.adjudicationApproved) {
        setAdjudicationComplete(true)
        if (journeyId && runner.activeScenario?.category === 'case') {
          setAdjudicatedCaseId(journeyId, runner.activeScenario.caseId)
        }
        const commScenarioId = resolveCommunicationScenarioId(
          'post_adjudication_draft',
          runner.activeScenario?.category === 'case' ? runner.activeScenario.caseId : null,
        )
        toast.success('Adjudication approved — ready for customer communication', {
          action: {
            label: 'Open Communication',
            onClick: () => {
              navigate('/labs/communication', {
                state: {
                  journeyId: journeyId ?? 'fraud_case_lifecycle',
                  scenarioId: commScenarioId,
                  journeyStepId: 'communicate',
                },
              })
            },
          },
        })
      } else if (decision === 'approve') {
        toast.success('Review approved')
      } else {
        toast.success(`Review: ${decision}`)
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Review failed')
    }
  }, [journeyId, navigate, runner])

  const commBlocked =
    category === 'communication' &&
    !useMock &&
    !apiDisconnected &&
    (adjudicationPreflight === 'missing' || adjudicationPreflight === 'not_approved' || adjudicationPreflight === 'error')

  const runDisabled =
    !runner.activeScenario ||
    runner.phase === 'running' ||
    (apiDisconnected && !useMock) ||
    commBlocked ||
    adjudicationPreflight === 'loading'

  return {
    useMock,
    runner,
    selectedId,
    journeyId,
    journeyStepId: locationState?.journeyStepId ?? null,
    adjudicationComplete,
    adjudicationPreflight,
    adjudicationInfo,
    commBlocked,
    runDisabled,
    handleSelect,
    handleRun,
    handleReview,
    commScenario: runner.activeScenario?.category === 'communication' ? runner.activeScenario as CommunicationScenario : null,
  }
}
