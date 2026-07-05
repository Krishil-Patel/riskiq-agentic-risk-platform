import type { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface CompactKpiItem {
  label: string
  value: string
  icon?: LucideIcon
}

interface CompactKpiStripProps {
  items: CompactKpiItem[]
  className?: string
}

export function CompactKpiStrip({ items, className }: CompactKpiStripProps) {
  return (
    <div
      className={cn(
        'grid grid-cols-2 gap-2 rounded-lg border border-border bg-card p-2 sm:grid-cols-4',
        className,
      )}
    >
      {items.map((item) => {
        const Icon = item.icon
        return (
          <div
            key={item.label}
            className="flex min-w-0 items-center gap-2.5 rounded-md bg-muted/25 px-3 py-2"
          >
            {Icon && (
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
                <Icon className="h-3.5 w-3.5" />
              </div>
            )}
            <div className="min-w-0">
              <p className="truncate text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                {item.label}
              </p>
              <p className="truncate text-sm font-semibold leading-tight" title={item.value}>
                {item.value}
              </p>
            </div>
          </div>
        )
      })}
    </div>
  )
}
