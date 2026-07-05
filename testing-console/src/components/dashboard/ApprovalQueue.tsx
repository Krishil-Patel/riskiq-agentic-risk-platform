import { Link } from 'react-router-dom'
import type { ApprovalItem } from '@/types'
import { AGENTS } from '@/lib/agentRegistry'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Chip } from '@/components/ui/Chip'
import { Button } from '@/components/ui/button'
import { formatDate } from '@/lib/utils'
import { cn } from '@/lib/utils'

const riskColors: Record<string, string> = {
  high: 'text-destructive',
  critical: 'text-destructive',
  medium: 'text-warning',
  low: 'text-success',
}

export function ApprovalQueue({ approvals }: { approvals: ApprovalItem[] }) {
  const pending = approvals.filter((a) => a.status === 'pending' || a.status === 'needs_edits')
  const shown = pending.slice(0, 4)
  const more = pending.length - shown.length

  return (
    <Card className="panel-reveal stagger-5">
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <div>
          <CardTitle className="text-xl">Approval Center</CardTitle>
          <p className="text-sm text-muted-foreground">{pending.length} pending review</p>
        </div>
        <Button variant="ghost" size="sm" asChild>
          <Link to="/approvals">View all</Link>
        </Button>
      </CardHeader>
      <CardContent className="space-y-3">
        {pending.length === 0 ? (
          <p className="text-sm text-muted-foreground">No pending approvals — queue is clear.</p>
        ) : (
          <>
            {shown.map((item) => (
              <div key={item.id} className="space-y-3 rounded-[1.2rem] border border-border/80 bg-muted/24 p-4 transition-transform duration-200 hover:-translate-y-1">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p className="truncate font-mono text-sm font-medium uppercase tracking-[0.12em]" title={item.case_id}>{item.case_id}</p>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <StatusBadge status={item.status} />
                      <Chip label={item.approval_type.replace(/_/g, ' ')} variant="template" />
                      <span className={cn('text-xs font-semibold uppercase', riskColors[item.risk_level])}>
                        {item.risk_level}
                      </span>
                    </div>
                    <p className="line-clamp-2 text-sm leading-relaxed text-muted-foreground" title={item.summary}>
                      {item.summary}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {AGENTS[item.agent_id].shortName} · {formatDate(item.created_at)}
                    </p>
                  </div>
                  <Button size="sm" variant="secondary" className="shrink-0" asChild>
                    <Link to="/approvals" state={{ selectedId: item.id }}>Review</Link>
                  </Button>
                </div>
              </div>
            ))}
            {more > 0 && (
              <p className="text-center text-sm text-muted-foreground">+{more} more pending</p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  )
}
