import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import type { ForecastPoint } from '@/types'
import { formatPeriodLabel } from '@/lib/utils'

export function ForecastLineChart({ data, height = 280 }: { data: ForecastPoint[]; height?: number }) {
  const chartData = data.map((d) => ({
    period: formatPeriodLabel(d.period),
    forecast: d.forecast_value,
    actual: d.actual_value ?? null,
  }))

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
        <XAxis dataKey="period" tick={{ fontSize: 11 }} stroke="var(--color-muted-foreground)" />
        <YAxis tick={{ fontSize: 11 }} stroke="var(--color-muted-foreground)" width={48} />
        <Tooltip contentStyle={{ background: 'var(--color-card)', border: '1px solid var(--color-border)', borderRadius: 8, fontSize: 12 }} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Line type="monotone" dataKey="forecast" stroke="var(--color-agent-forecast)" strokeWidth={2} dot={{ r: 3 }} name="Forecast" />
        <Line type="monotone" dataKey="actual" stroke="var(--color-primary)" strokeWidth={2} dot={{ r: 3 }} name="Actual" />
      </LineChart>
    </ResponsiveContainer>
  )
}
