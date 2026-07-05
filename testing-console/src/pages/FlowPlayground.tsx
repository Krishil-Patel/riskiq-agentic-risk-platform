import { useMemo, useState, useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Play, AlertTriangle, Info, CheckCircle2 } from 'lucide-react'
import { toast } from 'sonner'
import { ScenarioPicker } from '@/components/flow/ScenarioPicker'
import { AgentFlowCanvas } from '@/components/flow/AgentFlowCanvas'
import { ApiCallInspector } from '@/components/flow/ApiCallInspector'
import { ForecastResultsPanel } from '@/components/flow/ForecastResultsPanel'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { CommunicationScenario, ForecastScenario, Scenario } from '@/data/scenarios'
import { getExecutionStages, getScenario } from '@/data/scenarios'
import { useAgentFlowRunner } from '@/hooks/useAgentFlowRunner'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { fetchAdjudication } from '@/lib/api/httpClient'
import { mockRunAgent } from '@/lib/api/mockRunAgent'
import type { AdjudicationStatus } from '@/types'

interface FlowPlaygroundProps {
  defaultCategory?: 'case' | 'forecast' | 'communication'
  canRun?: boolean
  apiDisconnected?: boolean
}

type AdjudicationPreflight = 'idle' | 'loading' | 'approved' | 'missing' | 'not_approved' | 'error'

export function FlowPlayground({ defaultCategory = 'case', canRun = true, apiDisconnected = false }: FlowPlaygroundProps) {
  const useMock = resolveUseMock()
  const runner = useAgentFlowRunner(
    useMemo(
      () => ({
        useMock,
        mockRunAgent,
      }),
      [useMock],
    ),
  )

  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [adjudicationComplete, setAdjudicationComplete] = useState(false)
  const [adjudicationPreflight, setAdjudicationPreflight] = useState<AdjudicationPreflight>('idle')
  const [adjudicationInfo, setAdjudicationInfo] = useState<AdjudicationStatus | null>(null)
  const location = useLocation()

  useEffect(() => {
    const scenarioId = (location.state as { scenarioId?: string } | null)?.scenarioId
    if (!scenarioId) return
    const scenario = getScenario(scenarioId)
    if (scenario) {
      setSelectedId(scenario.id)
      runner.reset(scenario)
    }
  }, [location.state, runner.reset])

  useEffect(() => {
    if (defaultCategory !== 'communication') {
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
    return () => {
      cancelled = true
    }
  }, [apiDisconnected, defaultCategory, runner.activeScenario, useMock])

  function handleSelect(scenario: Scenario) {
    setSelectedId(scenario.id)
    setAdjudicationComplete(false)
    runner.reset(scenario)
  }

  async function handleRun() {
    if (!runner.activeScenario) return
    if (apiDisconnected && !useMock) {
      toast.error('Backend unavailable — update the connection mode in Settings')
      return
    }
    if (
      defaultCategory === 'communication' &&
      !useMock &&
      adjudicationPreflight !== 'approved' &&
      adjudicationPreflight !== 'idle'
    ) {
      toast.error('Case adjudication must be approved before running customer communication')
      return
    }
    try {
      const result = await runner.run(runner.activeScenario)
      if (result.status === 'completed' || result.status === 'interrupted') {
        toast.success(result.status === 'interrupted' ? 'Flow interrupted — review required' : 'Flow completed')
      } else if (result.status === 'failed') {
        toast.error(result.error ?? 'Run failed')
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Run failed')
    }
  }

  async function handleReview(decision: 'approve' | 'reject' | 'inconclusive' | 'revise') {
    if (!runner.activeScenario || runner.phase !== 'interrupted' || runner.reviewSubmitting) return
    const hitlAgent = runner.activeScenario.agents.find((id) => id === 7 || id === 6 || id === 5) as 5 | 6 | 7 | undefined
    if (!hitlAgent) return
    const threadId = runner.lastThreadIds[hitlAgent]
    if (!threadId) return
    try {
      const result = await runner.submitReview(hitlAgent, { threadId, decision })
      if (result.adjudicationApproved) {
        setAdjudicationComplete(true)
        toast.success('Adjudication approved — ready for customer communication', {
          action: {
            label: 'Open Communication',
            onClick: () => {
              window.location.href = '/labs/communication'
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
  }

  const agentIds = runner.activeScenario?.agents ?? []
  const commBlocked =
    defaultCategory === 'communication' &&
    !useMock &&
    !apiDisconnected &&
    (adjudicationPreflight === 'missing' || adjudicationPreflight === 'not_approved' || adjudicationPreflight === 'error')
  const runDisabled =
    !runner.activeScenario ||
    runner.phase === 'running' ||
    !canRun ||
    (apiDisconnected && !useMock) ||
    commBlocked ||
    adjudicationPreflight === 'loading'

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Agent Flow Playground</h1>
        <p className="text-sm text-muted-foreground">
          Select a scenario, run the flow, and watch each agent light up as its API is called.
        </p>
      </div>

      {defaultCategory === 'forecast' && (
        <div className="flex items-center gap-2 rounded-lg border border-info/30 bg-info/10 px-4 py-2 text-sm text-info">
          <Info className="h-4 w-4" />
          Agent 5 explains variance — it does not recompute forecast numbers.
        </div>
      )}

      {defaultCategory === 'communication' && (
        <div className="flex items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 px-4 py-2 text-sm text-warning">
          <AlertTriangle className="h-4 w-4" />
          Agent 6 drafts only. Dispatch requires human approval.
        </div>
      )}

      {defaultCategory === 'communication' && adjudicationPreflight === 'loading' && (
        <div className="rounded-lg border border-border bg-muted/30 px-4 py-2 text-sm text-muted-foreground">
          Checking adjudication status for {(runner.activeScenario as CommunicationScenario | null)?.caseId ?? 'case'}…
        </div>
      )}

      {defaultCategory === 'communication' && adjudicationPreflight === 'approved' && adjudicationInfo?.approved && (
        <div className="flex items-center gap-2 rounded-lg border border-success/30 bg-success/10 px-4 py-2 text-sm text-success">
          <CheckCircle2 className="h-4 w-4" />
          Adjudication approved for {adjudicationInfo.case_id} — customer communication can proceed.
        </div>
      )}

      {commBlocked && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            {adjudicationPreflight === 'missing'
              ? 'No adjudication found. Run a case scenario and approve Agent 7 workflow review first.'
              : adjudicationPreflight === 'not_approved'
                ? `Case not approved for communication (status: ${adjudicationInfo?.review_status ?? 'unknown'}).`
                : 'Could not verify adjudication status.'}
          </span>
          <Button size="sm" variant="secondary" asChild>
            <Link to="/labs/case-investigation">Case Investigation</Link>
          </Button>
        </div>
      )}

      {apiDisconnected && !useMock && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          Backend unavailable. Check the connected service in Settings or switch to sample data.
        </div>
      )}

      {runner.phase === 'interrupted' && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm">
          <AlertTriangle className="h-4 w-4 text-warning" />
          <span>
            {runner.reviewSubmitting
              ? 'Submitting review…'
              : `Human review required — ${runner.runResult?.review_status}`}
          </span>
          <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('approve')}>
            {runner.reviewSubmitting ? 'Submitting…' : 'Approve'}
          </Button>
          <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('reject')}>
            Reject
          </Button>
          {(runner.activeScenario?.agents.includes(6) || runner.activeScenario?.agents.includes(5)) && (
            <Button size="sm" variant="ghost" disabled={runner.reviewSubmitting} onClick={() => handleReview('revise')}>
              Request Changes
            </Button>
          )}
        </div>
      )}

      {adjudicationComplete && runner.phase === 'completed' && defaultCategory === 'case' && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-success/30 bg-success/10 px-4 py-3 text-sm text-success">
          <CheckCircle2 className="h-4 w-4" />
          <span>Adjudication complete — case is ready for customer communication.</span>
          <Button size="sm" variant="secondary" asChild>
            <Link to="/labs/communication">Open Communication</Link>
          </Button>
        </div>
      )}

      <div className="grid gap-4 xl:grid-cols-12">
        <Card className="xl:col-span-3">
          <CardHeader>
            <CardTitle>Scenario</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <ScenarioPicker
              selectedId={selectedId}
              onSelect={handleSelect}
              track={
                defaultCategory === 'forecast'
                  ? 'forecast-only'
                  : defaultCategory === 'communication'
                    ? 'communication-only'
                    : 'case-only'
              }
            />
            {runner.activeScenario && (
              <div className="rounded-lg bg-muted/40 p-3 text-xs text-muted-foreground">
                <p className="font-medium text-foreground">Expected flow</p>
                <p className="mt-1">{runner.activeScenario.expectedFlow}</p>
              </div>
            )}
            <Button className="w-full" disabled={runDisabled} onClick={handleRun}>
              <Play className="h-4 w-4" />
              {runner.phase === 'running' ? 'Running…' : 'Run Flow'}
            </Button>
          </CardContent>
        </Card>

        <Card className="xl:col-span-6">
          <CardHeader>
            <CardTitle>Agent Flow</CardTitle>
          </CardHeader>
          <CardContent>
            <AgentFlowCanvas
              agentIds={agentIds}
              agentStates={runner.agents}
              executionStages={runner.activeScenario ? getExecutionStages(runner.activeScenario) : undefined}
            />
          </CardContent>
        </Card>

        <Card className="xl:col-span-3">
          <CardHeader>
            <CardTitle>API Inspector</CardTitle>
          </CardHeader>
          <CardContent>
            <ApiCallInspector calls={runner.apiCalls} output={runner.runResult?.output} />
          </CardContent>
        </Card>
      </div>

      {defaultCategory === 'forecast' && runner.activeScenario?.category === 'forecast' && (
        <ForecastResultsPanel
          scenario={runner.activeScenario as ForecastScenario}
          completed={runner.phase === 'completed' || runner.phase === 'interrupted'}
        />
      )}
    </div>
  )
}
