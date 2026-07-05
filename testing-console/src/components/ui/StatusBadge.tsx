import { cn } from '@/lib/utils'

const styles: Record<string, string> = {
  completed: 'bg-success/15 text-success border-success/30',
  running: 'bg-info/15 text-info border-info/30',
  in_progress: 'bg-info/15 text-info border-info/30',
  failed: 'bg-destructive/15 text-destructive border-destructive/30',
  pending: 'bg-warning/15 text-warning border-warning/30',
  interrupted: 'bg-warning/15 text-warning border-warning/30',
  approved: 'bg-success/15 text-success border-success/30',
  rejected: 'bg-destructive/15 text-destructive border-destructive/30',
  needs_edits: 'bg-warning/15 text-warning border-warning/30',
  success: 'bg-success/15 text-success border-success/30',
  info: 'bg-info/15 text-info border-info/30',
  warning: 'bg-warning/15 text-warning border-warning/30',
  error: 'bg-destructive/15 text-destructive border-destructive/30',
  queued: 'bg-muted text-muted-foreground border-border',
}

const labels: Record<string, string> = {
  interrupted: 'Awaiting Review',
  completed: 'Completed',
  failed: 'Failed',
  running: 'In Progress',
  in_progress: 'In Progress',
  pending: 'Pending',
  approved: 'Approved',
  rejected: 'Rejected',
  needs_edits: 'Needs Edits',
  success: 'Success',
  info: 'Info',
  warning: 'Warning',
  error: 'Error',
  queued: 'Queued',
}

export function StatusBadge({ status, className }: { status: string; className?: string }) {
  const key = status as keyof typeof styles
  const label = labels[status] ?? status.replace(/_/g, ' ')
  return (
    <span className={cn('inline-flex items-center rounded-full border px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.16em] shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]', styles[key] ?? styles.pending, className)}>
      {label}
    </span>
  )
}
