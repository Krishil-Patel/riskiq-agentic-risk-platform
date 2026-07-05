import { Plus } from 'lucide-react'
import { cn } from '@/lib/utils'

const variants = {
  evidence: 'border-agent-fraud/30 bg-agent-fraud/10 text-agent-fraud',
  template: 'border-agent-comm/30 bg-agent-comm/10 text-agent-comm',
  highRisk: 'border-destructive/30 bg-destructive/10 text-destructive',
  channel: 'border-info/30 bg-info/10 text-info',
  source: 'border-agent-forecast/30 bg-agent-forecast/10 text-agent-forecast',
  default: 'border-border bg-muted text-muted-foreground',
  add: 'border-dashed border-border bg-transparent text-muted-foreground hover:border-primary hover:text-primary',
} as const

export type ChipVariant = keyof typeof variants

interface ChipProps {
  label: string
  variant?: ChipVariant
  selected?: boolean
  onClick?: () => void
  className?: string
}

export function Chip({ label, variant = 'default', selected, onClick, className }: ChipProps) {
  const isAdd = variant === 'add'
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-sm font-medium transition-[transform,border-color,color,background-color,box-shadow] duration-200 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]',
        variants[variant],
        selected && 'ring-2 ring-primary/40',
        onClick && 'cursor-pointer hover:-translate-y-0.5',
        !onClick && 'cursor-default',
        className,
      )}
    >
      {isAdd && <Plus className="h-3 w-3" />}
      <span className="min-w-0 max-w-full overflow-hidden text-ellipsis whitespace-nowrap">
        {label}
      </span>
    </button>
  )
}
