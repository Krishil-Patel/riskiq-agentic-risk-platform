import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface NextStepNoticeProps {
  open: boolean
  onDismiss: () => void
  title: string
  description: string
  ctaLabel: string
  to: string
  state?: Record<string, unknown>
  className?: string
}

export function NextStepNotice({
  open,
  onDismiss,
  title,
  description,
  ctaLabel,
  to,
  state,
  className,
}: NextStepNoticeProps) {
  if (!open) return null

  return (
    <div
      className={cn(
        'fixed bottom-4 right-4 z-40 w-[min(24rem,calc(100vw-2rem))] rounded-lg border border-border bg-card/95 p-4 shadow-lg backdrop-blur',
        className,
      )}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-start gap-3">
        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-border bg-muted/40">
          <CheckCircle2 className="h-4 w-4 text-success" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="text-sm font-medium">{title}</p>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">{description}</p>
            </div>
            <button
              type="button"
              onClick={onDismiss}
              className="rounded-sm p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              aria-label="Dismiss notification"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="mt-3 flex justify-end">
            <Button asChild size="sm">
              <Link to={to} state={state}>
                {ctaLabel}
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
