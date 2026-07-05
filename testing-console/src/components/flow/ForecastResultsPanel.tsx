import { useEffect, useState } from 'react'
import { ForecastLineChart } from '@/components/charts/ForecastLineChart'
import { VarianceBarChart } from '@/components/charts/VarianceBarChart'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { fetchForecastExplanationDraft, fetchForecastRun } from '@/lib/api/httpClient'
import { normalizeForecastDetail } from '@/lib/forecastMappers'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { mockForecasts } from '@/data/mockForecasts'
import type { ForecastDetail } from '@/types'
import type { ForecastScenario } from '@/data/scenarios'

export function ForecastResultsPanel({
  scenario,
  completed,
  agent5Output,
}: {
  scenario: ForecastScenario | null
  completed: boolean
  agent5Output?: Record<string, unknown>
}) {
  const [forecast, setForecast] = useState<ForecastDetail | null>(null)

  useEffect(() => {
    if (!scenario || !completed) {
      setForecast(null)
      return
    }
    const useMock = resolveUseMock()
    if (useMock) {
      const f = mockForecasts.find((x) => x.forecast_run_id === scenario.forecastRunId)
      setForecast(f ?? null)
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
  }, [scenario, completed, agent5Output])

  if (!completed || !forecast) return null

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 rounded-lg border border-info/30 bg-info/10 px-4 py-2 text-xs text-info">
        Charts loaded after Agent 5 completed — numbers from DB, explanation from agent output.
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Forecast vs Actual</CardTitle></CardHeader>
          <CardContent><ForecastLineChart data={forecast.forecast_points} /></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Variance Breakdown</CardTitle></CardHeader>
          <CardContent><VarianceBarChart drivers={forecast.drivers} /></CardContent>
        </Card>
      </div>
    </div>
  )
}
