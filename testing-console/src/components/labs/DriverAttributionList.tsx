import type { ForecastDriver } from '@/types'
import { cn, formatPercent } from '@/lib/utils'

interface DriverAttributionListProps {
  drivers: ForecastDriver[]
  limit?: number
}

export function DriverAttributionList({ drivers, limit = 4 }: DriverAttributionListProps) {
  const sorted = [...drivers].sort((a, b) => a.rank - b.rank).slice(0, limit)

  if (sorted.length === 0) {
    return <p className="text-xs text-muted-foreground">No driver attribution available.</p>
  }

  return (
    <div className="space-y-2.5">
      {sorted.map((driver) => {
        const pct = Math.abs(driver.attribution_pct) * 100
        const positive = driver.attributed_variance >= 0
        return (
          <div key={driver.driver_id} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-medium">{driver.driver_name.replace(/_/g, ' ')}</span>
              <span className={cn('shrink-0 tabular-nums', positive ? 'text-primary' : 'text-success')}>
                {formatPercent(positive ? pct : -pct)}
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-muted">
              <div
                className={cn('h-full rounded-full transition-all', positive ? 'bg-primary/80' : 'bg-success/80')}
                style={{ width: `${Math.min(100, pct)}%` }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}
