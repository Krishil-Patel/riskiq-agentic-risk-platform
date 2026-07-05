import { Link } from 'react-router-dom'
import type { ActivityEvent } from '@/types'
import { AGENTS } from '@/lib/agentRegistry'
import { formatDate } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const VISIBLE_COUNT = 6

export function ActivityFeed({ events, className }: { events: ActivityEvent[]; className?: string }) {
  const visible = events.slice(0, VISIBLE_COUNT)
  const more = events.length - visible.length

  return (
    <Card className={cn('panel-reveal stagger-4 flex flex-col overflow-hidden', className)}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-xl">Activity Feed</CardTitle>
        <Button variant="ghost" size="sm" asChild>
          <Link to="/logs">View logs</Link>
        </Button>
      </CardHeader>
      <CardContent className="flex min-h-0 flex-1 flex-col pt-0">
        <div className="flex min-h-0 flex-1 flex-col rounded-[1.2rem] border border-border/80 bg-muted/22 p-4">
          <div className="min-h-0 flex-1 space-y-1 overflow-y-auto pr-1">
            {visible.length === 0 ? (
              <p className="text-sm text-muted-foreground">No recent activity.</p>
            ) : (
              visible.map((e) => (
                <div key={e.id} className="flex gap-3 rounded-xl border border-transparent px-2 py-2 transition-colors hover:border-border/60 hover:bg-background/30">
                  <div
                    className={cn(
                      'mt-1.5 h-2 w-2 shrink-0 rounded-full shadow-[0_0_10px_currentColor]',
                      e.type === 'success' && 'bg-success',
                      e.type === 'warning' && 'bg-warning',
                      e.type === 'error' && 'bg-destructive',
                      e.type === 'info' && 'bg-info',
                    )}
                  />
                  <div className="min-w-0 flex-1">
                    <p className="line-clamp-2 text-sm leading-relaxed text-foreground" title={e.message}>
                      {e.message}
                    </p>
                    <p className="mt-1 text-xs uppercase tracking-[0.14em] text-muted-foreground">
                      {formatDate(e.timestamp)}
                      {e.agent_id && ` · ${AGENTS[e.agent_id]?.shortName ?? `Agent ${e.agent_id}`}`}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
          {more > 0 && (
            <p className="mt-auto shrink-0 pt-2 text-center text-xs text-muted-foreground">
              <Link to="/logs" className="text-primary hover:underline">
                +{more} more in logs
              </Link>
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
