import type { ForecastDetail, Horizon } from '@/types'

function lastPctVariance(
  points: Array<{ forecast_value: number; actual_value?: number | null }>,
): number | undefined {
  const withActual = points.filter((p) => p.actual_value != null)
  const last = withActual[withActual.length - 1]
  if (!last || last.forecast_value === 0) return undefined
  return ((last.actual_value! - last.forecast_value) / last.forecast_value) * 100
}

function meanAbsoluteError(
  points: Array<{ forecast_value: number; actual_value?: number | null }>,
): number | undefined {
  const errors = points
    .filter((p) => p.actual_value != null)
    .map((p) => Math.abs(p.actual_value! - p.forecast_value))
  if (!errors.length) return undefined
  return errors.reduce((sum, value) => sum + value, 0) / errors.length
}

export function normalizeForecastDetail(
  raw: Record<string, unknown>,
  explanation?: Record<string, unknown> | null,
): ForecastDetail {
  const points = (raw.forecast_points ?? []) as Array<{
    period: string
    forecast_value: number
    actual_value?: number | null
  }>
  const driversRaw = (raw.drivers ?? []) as Array<Record<string, unknown>>
  const varianceTable = (explanation?.variance_table ?? []) as Array<{ pct_variance?: number | null }>

  let variance_pct =
    (explanation?.variance_pct as number | undefined) ??
    varianceTable[varianceTable.length - 1]?.pct_variance ??
    lastPctVariance(points)

  const mae = (explanation?.mae as number | undefined) ?? meanAbsoluteError(points)

  const drivers = driversRaw.map((driver, index) => ({
    driver_id: String(driver.driver_id ?? `drv_${index}`),
    driver_name: String(driver.driver_name ?? 'unknown'),
    attributed_variance: Number(driver.attributed_variance ?? 0),
    attribution_pct: Number(driver.attribution_pct ?? 0),
    rank: Number(driver.rank ?? index + 1),
  }))

  const top_driver = drivers[0]?.driver_name ?? '—'
  const narrative = String(
    explanation?.narrative ?? explanation?.variance_summary ?? 'No explanation narrative available.',
  )

  return {
    forecast_run_id: String(raw.forecast_run_id),
    batch_execution_id: raw.batch_execution_id as string | undefined,
    horizon: raw.horizon as Horizon,
    metric: String(raw.metric ?? 'txn_count'),
    unit: String(raw.unit ?? 'count'),
    status: String(raw.status ?? 'reconciled'),
    produced_at: String(raw.produced_at ?? ''),
    forecast_points: points.map((point) => ({
      period: point.period,
      forecast_value: point.forecast_value,
      actual_value: point.actual_value ?? undefined,
    })),
    actuals: (raw.actuals ?? []) as ForecastDetail['actuals'],
    drivers,
    variance_pct: variance_pct ?? 0,
    mae: mae ?? 0,
    top_driver,
    drift_detected: Math.abs(variance_pct ?? 0) > 10,
    narrative,
    sources: [String(raw.forecast_run_id), 'reconciled_actuals', 'driver_attribution_table'],
  }
}
