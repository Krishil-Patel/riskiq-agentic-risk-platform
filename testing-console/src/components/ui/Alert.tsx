import type { LucideIcon } from 'lucide-react'
import { AlertCircle, AlertTriangle, CheckCircle2, Info } from 'lucide-react'
import { cn } from '@/lib/utils'

const variants = {
  success: {
    container: 'border-success/30 bg-success/10 text-success shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]',
    icon: CheckCircle2,
  },
  warning: {
    container: 'border-warning/30 bg-warning/10 text-warning shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]',
    icon: AlertTriangle,
  },
  error: {
    container: 'border-destructive/30 bg-destructive/10 text-destructive shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]',
    icon: AlertCircle,
  },
  info: {
    container: 'border-info/30 bg-info/10 text-info shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]',
    icon: Info,
  },
} as const

export type AlertVariant = keyof typeof variants

interface AlertProps {
  variant: AlertVariant
  title?: string
  children: React.ReactNode
  icon?: LucideIcon
  className?: string
}

export function Alert({ variant, title, children, icon, className }: AlertProps) {
  const config = variants[variant]
  const Icon = icon ?? config.icon
  return (
    <div className={cn('glass-panel flex gap-3 rounded-[1rem] border px-4 py-3 text-sm', config.container, className)}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="min-w-0 flex-1">
        {title && <p className="display-face text-sm font-bold">{title}</p>}
        <div className={cn(title && 'mt-0.5', 'text-current/90')}>{children}</div>
      </div>
    </div>
  )
}
