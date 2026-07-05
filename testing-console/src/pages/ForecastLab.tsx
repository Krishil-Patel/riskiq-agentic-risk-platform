import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import { Play } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ScenarioPicker } from '@/components/flow/ScenarioPicker'
import { CompactKpiStrip } from '@/components/labs/CompactKpiStrip'
import { JourneyStepper } from '@/components/journey/JourneyStepper'
import { Alert } from '@/components/ui/Alert'
import { Chip } from '@/components/ui/Chip'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { EmptyState, LoadingState } from '@/components/ui/EmptyState'
import { useLabRunner } from '@/hooks/useLabRunner'
import { useJourneyProgress } from '@/hooks/useJourneyProgress'
import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { fetchForecastExplanationDraft, fetchForecastRun } from '@/lib/api/httpClient'
import { normalizeForecastDetail } from '@/lib/forecastMappers'
import { getAgentOutput } from '@/lib/runOutput'
import { mockForecasts } from '@/data/mockForecasts'
import { AGENTS } from '@/lib/agentRegistry'
import type { ForecastDetail } from '@/types'
import type { ForecastScenario } from '@/data/scenarios'
import { formatLatency, formatMetric, formatPercent } from '@/lib/utils'
import { TrendingUp, BarChart3, Activity, Target } from 'lucide-react'
import { getReportIdForForecastScenario } from '@/data/journeys'
import { NextStepNotice } from '@/components/journey/NextStepNotice'

const ForecastLineChart = lazy(() =>
  import('@/components/charts/ForecastLineChart').then((module) => ({ default: module.ForecastLineChart })),
)
const VarianceBarChart = lazy(() =>
  import('@/components/charts/VarianceBarChart').then((module) => ({ default: module.VarianceBarChart })),
)
const CogneeMemoryPanel = lazy(() =>
  import('@/components/memory/CogneeMemoryPanel').then((module) => ({ default: module.CogneeMemoryPanel })),
)

export function ForecastLab() {
  const useMock = resolveUseMock()
  const { status } = useApiHealth(!useMock)
  const apiDisconnected = !useMock && status === 'disconnected'
  const lab = useLabRunner('forecast', apiDisconnected)
  const { runner, selectedId, journeyId, journeyStepId, runDisabled, handleSelect, handleRun } = lab
  const scenario = runner.activeScenario?.category === 'forecast' ? runner.activeScenario as ForecastScenario : null
  const [forecast, setForecast] = useState<ForecastDetail | null>(null)
  const [nextStepOpen, setNextStepOpen] = useState(false)
  const completedRef = useRef(false)
  const completed = runner.phase === 'completed' || runner.phase === 'interrupted'
  const agent5 = AGENTS[5]
  const agent5Output = getAgentOutput(runner.runResult, 5)

  const currentStepId =
    journeyStepId === 'report' && !completed ? 'explain' : (journeyStepId ?? 'explain')
  const { journey, stepStatus } = useJourneyProgress({
    journeyId: journeyId ?? 'forecast_reporting',
    scenarioId: selectedId,
    currentStepId,
    labPath: '/labs/forecast',
    runnerPhase: runner.phase,
  })

  const linkedReportId = scenario ? getReportIdForForecastScenario(scenario.id) : undefined

  useEffect(() => {
    if (completed && linkedReportId && !completedRef.current) {
      setNextStepOpen(true)
    }
    completedRef.current = completed
  }, [completed, linkedReportId])

  useEffect(() => {
    if (!scenario || !completed) {
      setForecast(null)
      return
    }
    if (useMock) {
      setForecast(mockForecasts.find((f) => f.forecast_run_id === scenario.forecastRunId) ?? null)
      return
    }

    let cancelled = false
    Promise.all([
      fetchForecastRun(scenario.forecastRunId, scenario.horizon),
      fetchForecastExplanationDraft(scenario.forecastRunId, scenario.horizon).catch(() => null),
    ])
      .then(([runData, draft]) => {
        if (cancelled) return
        const explanation = { ...(draft ?? {}), ...(agent5Output ?? {}) }
        setForecast(normalizeForecastDetail(runData, explanation))
      })
      .catch(() => {
        if (!cancelled) setForecast(null)
      })

    return () => {
      cancelled = true
    }
  }, [scenario, completed, useMock, agent5Output])

  const topDriver = forecast?.drivers[0]
  const driftLabel = forecast?.drift_detected
    ? 'Drift detected'
    : topDriver?.attribution_pct != null
      ? `Seasonality ${formatPercent(topDriver.attribution_pct * 100)}`
      : '—'

  return (
    <div className="space-y-4">
      {linkedReportId && (
        <NextStepNotice
          open={nextStepOpen}
          onDismiss={() => setNextStepOpen(false)}
          title="Forecast explanation complete"
          description="Variance analysis is ready. Continue to reporting with the linked July 3 run context and Forecast Explanation output."
          ctaLabel="Continue to reporting"
          to="/labs/reporting"
          state={{
            journeyId: journeyId ?? 'forecast_reporting',
            reportId: linkedReportId,
            journeyStepId: 'report',
          }}
        />
      )}

      <div>
        <h1 className="text-2xl font-bold tracking-tight">Forecast & Reporting Lab</h1>
        <p className="text-sm text-muted-foreground">Forecast track — Forecast Explanation links directly into Reporting.</p>
      </div>

      <Alert variant="info">Forecast Explanation explains variance — it does not recompute forecast numbers.</Alert>

      {journey && (
        <JourneyStepper
          journey={journey}
          currentStepId={currentStepId}
          stepStatus={stepStatus}
          journeyId={journeyId ?? 'forecast_reporting'}
        />
      )}

      {completed && forecast && (
        <CompactKpiStrip
          items={[
            { label: 'Forecast vs Actual', value: formatPercent(forecast.variance_pct), icon: TrendingUp },
            { label: 'MAE', value: formatMetric(forecast.mae, forecast.unit), icon: BarChart3 },
            { label: 'Drift / Seasonality', value: driftLabel, icon: Activity },
            { label: 'Top Driver', value: forecast.top_driver.replace(/_/g, ' '), icon: Target },
          ]}
        />
      )}

      <div className="grid items-stretch gap-4 xl:grid-cols-12">
        <Card className="h-full xl:col-span-3 xl:sticky xl:top-4">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Select Forecast Inputs</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="max-h-52 overflow-y-auto pr-1">
              <ScenarioPicker selectedId={selectedId} onSelect={handleSelect} track="forecast-only" showSelectedDetail={false} />
            </div>
            {scenario && (
              <div className="rounded-[1rem] border border-border/80 bg-muted/18 p-3">
                <p className="display-face text-sm font-semibold tracking-[0.08em] text-[var(--data-ink)]">{scenario.label}</p>
                <p className="mt-2 text-sm leading-relaxed text-foreground/92">{scenario.description}</p>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{scenario.story}</p>
              </div>
            )}
            <div className="space-y-2">
              <Label>Time Range</Label>
              <Select defaultValue="7d" disabled>
                <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="7d">Last 7 days</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Granularity</Label>
              <Select value={scenario?.horizon ?? 'daily'} disabled>
                <SelectTrigger className="text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="daily">Daily</SelectItem>
                  <SelectItem value="monthly">Monthly</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <Button className="w-full" disabled={runDisabled || !scenario} onClick={() => handleRun()}>
              <Play className="h-4 w-4" />
              {runner.phase === 'running' ? 'Running…' : 'Load & Explain'}
            </Button>
          </CardContent>
        </Card>

        <div className="space-y-4 xl:col-span-9 xl:flex xl:h-full xl:flex-col xl:gap-4 xl:space-y-0">
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Forecast vs Actual</CardTitle>
              </CardHeader>
              <CardContent>
                {completed && forecast ? (
                  <Suspense fallback={<LoadingState message="Loading chart…" />}>
                    <ForecastLineChart data={forecast.forecast_points} height={240} />
                  </Suspense>
                ) : (
                  <EmptyState title="No chart data" description="Run a scenario to compare forecast and actuals." />
                )}
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Variance Breakdown</CardTitle>
              </CardHeader>
              <CardContent>
                {completed && forecast ? (
                  <Suspense fallback={<LoadingState message="Loading chart…" />}>
                    <VarianceBarChart drivers={forecast.drivers} height={220} />
                  </Suspense>
                ) : (
                  <EmptyState title="No variance breakdown" description="Driver attribution appears after Forecast Explanation runs." />
                )}
              </CardContent>
            </Card>
          </div>

          {completed && forecast ? (
            <div className="grid gap-4 md:grid-cols-2 xl:flex-1">
              <Card className="h-full">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Execution</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {agent5.nodes.map((node, i) => {
                    const state = runner.agents.find((a) => a.agentId === 5)
                    const done = state?.phase === 'completed'
                    return (
                      <div key={node} className="flex items-center justify-between rounded-md bg-muted/40 px-2.5 py-1.5 text-xs">
                        <span className="truncate font-mono">{node}</span>
                        <div className="flex shrink-0 items-center gap-1.5">
                          <StatusBadge status={done ? 'completed' : runner.phase === 'running' && i <= (state?.currentNodeIndex ?? -1) ? 'running' : 'pending'} />
                          <span className="text-muted-foreground">{formatLatency(200 + i * 120)}</span>
                        </div>
                      </div>
                    )
                  })}
                </CardContent>
              </Card>
              <Card className="h-full">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Explanation Narrative</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm leading-relaxed text-muted-foreground">{forecast.narrative}</p>
                  <div className="mt-3">
                    <p className="mb-1.5 text-xs font-medium">Sources</p>
                    <div className="flex flex-wrap gap-1.5">
                      {forecast.sources.map((s) => (
                        <Chip key={s} label={s} variant="source" />
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          ) : (
            <Card>
              <CardContent className="py-8">
                <EmptyState
                  title="Ready to explain variance"
                  description="Pick a forecast scenario and run Forecast Explanation to load charts, driver attribution, and a grounded narrative."
                />
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Cognee Memory</CardTitle></CardHeader>
        <CardContent>
          <Suspense fallback={<LoadingState message="Loading memory…" />}>
            <CogneeMemoryPanel
              loadGlobalEvents={completed}
              agentResults={runner.runResult?.agents}
              hasRun={completed}
            />
          </Suspense>
        </CardContent>
      </Card>
    </div>
  )
}
