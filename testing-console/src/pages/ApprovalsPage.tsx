import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { mockApi } from '@/lib/api/mockApi'
import { httpApi } from '@/lib/api/httpApi'
import { mockApprovals } from '@/data/mockApprovals'
import type { ApprovalItem } from '@/types'
import { AGENTS } from '@/lib/agentRegistry'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { formatDate } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { EmptyState, LoadingState } from '@/components/ui/EmptyState'

const riskColors: Record<string, string> = {
  high: 'text-destructive',
  critical: 'text-destructive',
  medium: 'text-warning',
  low: 'text-success',
}

export function ApprovalsPage() {
  const location = useLocation()
  const initialId = (location.state as { selectedId?: string } | null)?.selectedId
  const [approvals, setApprovals] = useState<ApprovalItem[]>([])
  const [selected, setSelected] = useState<ApprovalItem | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const useMock = resolveUseMock()
    const api = useMock ? mockApi : httpApi
    api.listApprovals()
      .then((data) => {
        const items = useMock ? (data.length > 0 ? data : mockApprovals) : data
        setApprovals(items)
        if (initialId) {
          setSelected(items.find((a) => a.id === initialId) ?? null)
        }
        setError(null)
      })
      .catch((err) => {
        if (useMock) {
          setApprovals(mockApprovals)
          return
        }
        setApprovals([])
        setSelected(null)
        setError(err instanceof Error ? err.message : 'Failed to load approvals')
      })
      .finally(() => setLoading(false))
  }, [initialId])

  if (loading) return <LoadingState message="Loading approvals…" />

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Approvals</h1>
        <p className="text-sm text-muted-foreground">Human review queue for adjudication and communication</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-base">Pending Approvals</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {approvals.length === 0 ? (
              <EmptyState
                title={error ? 'Approvals unavailable' : 'Queue clear'}
                description={error ? error : 'No pending human-review items in the live queue.'}
              />
            ) : (
              approvals.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelected(item)}
                  className={cn(
                    'w-full rounded-lg border p-3 text-left transition-colors hover:bg-muted/30',
                    selected?.id === item.id && 'border-primary bg-primary/5',
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium">{item.case_id}</span>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">{item.summary}</p>
                  <div className="mt-1 flex items-center gap-2 text-[10px] text-muted-foreground">
                    <span className={cn('font-semibold uppercase', riskColors[item.risk_level])}>{item.risk_level}</span>
                    <span>·</span>
                    <span>{AGENTS[item.agent_id].shortName}</span>
                    <span>·</span>
                    <span>{formatDate(item.created_at)}</span>
                  </div>
                </button>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="text-base">Approval Detail</CardTitle></CardHeader>
          <CardContent>
            {selected ? (
              <div className="space-y-4">
                <div>
                  <p className="text-sm font-medium">{selected.summary}</p>
                  <p className="mt-1 text-xs text-muted-foreground">Type: {selected.approval_type.replace(/_/g, ' ')}</p>
                </div>
                <div>
                  <p className="mb-2 text-xs font-medium">Agent Output</p>
                  <JsonViewer data={selected.agent_output} />
                </div>
                <div>
                  <p className="mb-2 text-xs font-medium">Audit Trail</p>
                  <div className="space-y-1">
                    {selected.audit_trail.map((e) => (
                      <p key={e.timestamp} className="text-[10px] text-muted-foreground">
                        {formatDate(e.timestamp)} — {e.action} ({e.actor})
                      </p>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">Select an approval to view details</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
