import { Link } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'

interface MetricCardProps {
  title: string
  value: string | number
  subtitle?: string
  icon?: LucideIcon
  trend?: string
  trendTone?: 'positive' | 'negative' | 'neutral'
  href?: string
  className?: string
}

export function MetricCard({
  title,
  value,
  icon: Icon,
  href,
  className,
}: MetricCardProps) {
  const inner = (
    <CardContent className="relative flex min-h-[152px] flex-col overflow-hidden p-5 md:p-5.5">
      <div className="absolute inset-x-6 top-0 h-px bg-[linear-gradient(90deg,transparent,var(--shell-grid),transparent)]" />
      <div className="grid min-h-full grid-cols-[minmax(0,1fr)_auto] items-start gap-4">
        <div className="min-w-0 space-y-3">
          <p className="eyebrow min-h-[2.15rem] text-muted-foreground">{title}</p>
          <p className="data-kpi max-w-full text-[3.35rem] leading-[0.9] tracking-[0.02em] text-[var(--data-ink)] sm:text-[4rem]">{value}</p>
        </div>
        {Icon && (
          <div className="flex h-[4.2rem] w-[4.2rem] shrink-0 items-center justify-center rounded-[1.1rem] border border-primary/25 bg-primary/10 text-primary shadow-[0_0_24px_color-mix(in_srgb,var(--color-primary)_14%,transparent)]">
            <Icon className="h-6.5 w-6.5" />
          </div>
        )}
      </div>
    </CardContent>
  )

  if (href) {
    return (
      <Link to={href} className={cn('block rounded-[1.25rem] transition-transform duration-200 hover:-translate-y-1', className)}>
        {inner}
      </Link>
    )
  }

  return (
    <Card className={cn('transition-transform duration-200 hover:-translate-y-1', className)}>
      {inner}
    </Card>
  )
}
