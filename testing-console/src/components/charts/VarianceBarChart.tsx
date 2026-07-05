import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Cell } from 'recharts'
import type { ForecastDriver } from '@/types'

const COLORS = ['var(--color-agent-forecast)', 'var(--color-primary)', 'var(--color-agent-anomaly)', 'var(--color-agent-fraud)']

export function VarianceBarChart({ drivers, height = 220 }: { drivers: ForecastDriver[]; height?: number }) {
  const data = drivers.map((d) => ({
    name: d.driver_name.replace(/_/g, ' '),
    fullName: d.driver_name,
    value: d.attributed_variance,
    share: d.attribution_pct,
  }))
  const maxLabelLen = Math.max(...data.map((d) => d.name.length), 8)
  const yWidth = Math.min(140, maxLabelLen * 7)

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16, top: 8, bottom: 8 }}>
        <XAxis type="number" tick={{ fontSize: 11 }} stroke="var(--color-muted-foreground)" />
        <YAxis
          type="category"
          dataKey="name"
          tick={{ fontSize: 10 }}
          width={yWidth}
          stroke="var(--color-muted-foreground)"
          tickFormatter={(v: string) => (v.length > 18 ? `${v.slice(0, 16)}…` : v)}
        />
        <Tooltip
          cursor={{ fill: 'var(--color-muted)', opacity: 0.18 }}
          content={({ active, payload }) => {
            const item = payload?.[0]?.payload as { fullName: string; value: number; share: number } | undefined
            if (!active || !item) return null
            return (
              <div
                style={{
                  background: 'var(--color-card)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 12,
                  color: 'var(--color-foreground)',
                  padding: '0.75rem 0.875rem',
                  fontSize: 12,
                  boxShadow: '0 14px 36px rgba(0, 0, 0, 0.28)',
                }}
              >
                <p style={{ margin: 0, fontWeight: 600, textTransform: 'capitalize' }}>{item.fullName.replace(/_/g, ' ')}</p>
                <div style={{ marginTop: 8, display: 'grid', gap: 4 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 16 }}>
                    <span style={{ color: 'var(--color-muted-foreground)' }}>Variance</span>
                    <span>{item.value}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 16 }}>
                    <span style={{ color: 'var(--color-muted-foreground)' }}>Share of variance</span>
                    <span>{(item.share * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            )
          }}
        />
        <Bar dataKey="value" radius={[0, 4, 4, 0]}>
          {data.map((entry, i) => (
            <Cell key={entry.fullName} fill={COLORS[i % COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
