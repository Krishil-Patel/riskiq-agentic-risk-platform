import { useState, useEffect, useCallback } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { toast } from 'sonner'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/EmptyState'
import { ApiCallInspector } from '@/components/flow/ApiCallInspector'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Button } from '@/components/ui/button'
import { formatDate } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { submitReviewCall } from '@/lib/api/httpClient'
import {
  HISTORY_EVENT,
  loadSessionHistory,
  patchSessionHistoryAfterReview,
} from '@/lib/flow/sessionHistory'
import type { SessionRunRecord } from '@/types'

function canResumeReview(run: SessionRunRecord): boolean {
  return (
    run.status === 'interrupted' &&
    Boolean(run.workflowThreadId) &&
    Boolean(run.caseId || run.workflowEntityId) &&
    Boolean(run.hitlAgentId)
  )
}

function reviewLabPath(agentId: SessionRunRecord['hitlAgentId']): string {
  if (agentId === 1) return '/labs/operations/batch'
  if (agentId === 2) return '/labs/operations/features'
  if (agentId === 8) return '/labs/operations/validation'
  if (agentId === 9) return '/labs/reporting'
  if (agentId === 6) return '/labs/communication'
  return '/labs/case-investigation'
}

export function RunHistory() {
  const location = useLocation()
  const highlightRunId = (location.state as { highlightRunId?: string } | null)?.highlightRunId
  const [runs, setRuns] = useState<SessionRunRecord[]>(loadSessionHistory)
  const [selected, setSelected] = useState<SessionRunRecord | null>(null)
  const [reviewing, setReviewing] = useState(false)
  const runGroups = runs
    .map((run) => ({
      runId: run.id,
      run,
    }))
    .sort((a, b) => b.run.startedAt.localeCompare(a.run.startedAt))

  const refresh = useCallback(() => {
    const loaded = loadSessionHistory()
    setRuns(loaded)
    setSelected((prev) => {
      if (prev) return loaded.find((r) => r.id === prev.id) ?? null
      if (highlightRunId) return loaded.find((r) => r.id === highlightRunId) ?? null
      return null
    })
  }, [highlightRunId])

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === 'flow_session_history') refresh()
    }
    const onCustom = () => refresh()
    window.addEventListener('storage', onStorage)
    window.addEventListener(HISTORY_EVENT, onCustom)
    return () => {
      window.removeEventListener('storage', onStorage)
      window.removeEventListener(HISTORY_EVENT, onCustom)
    }
  }, [refresh])

  useEffect(() => {
    if (highlightRunId && runs.length > 0) {
      const match = runs.find((r) => r.id === highlightRunId)
      if (match) setSelected(match)
    }
  }, [highlightRunId, runs])

  async function handleHistoryReview(
    run: SessionRunRecord,
    decision: 'approve' | 'reject' | 'inconclusive',
  ) {
    if (!run.workflowThreadId || !run.hitlAgentId) return
    setReviewing(true)
    try {
      const params =
        run.hitlAgentId === 1
          ? { executionId: run.workflowEntityId, threadId: run.workflowThreadId }
          : run.hitlAgentId === 2
            ? { featureSet: run.workflowEntityId, threadId: run.workflowThreadId }
            : run.hitlAgentId === 8
              ? { modelVersion: run.workflowEntityId, threadId: run.workflowThreadId }
              : run.hitlAgentId === 9
                ? { reportId: run.workflowEntityId, threadId: run.workflowThreadId }
                : { caseId: run.caseId, threadId: run.workflowThreadId }
      const { response, log } = await submitReviewCall(
        run.hitlAgentId,
        params,
        { threadId: run.workflowThreadId, decision },
      )
      if (response.error) {
        throw new Error(response.error)
      }
      const newStatus = response.interrupted ? 'interrupted' : 'completed'
      const patched = patchSessionHistoryAfterReview(run.id, log, newStatus)
      refresh()
      if (patched) setSelected(patched)
      if (decision === 'approve' && run.hitlAgentId === 7 && !response.interrupted) {
        toast.success('Adjudication approved — ready for customer communication', {
          action: {
            label: 'Open Communication',
            onClick: () => {
              window.location.href = '/labs/communication'
            },
          },
        })
      } else {
        toast.success(`Review: ${decision}`)
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Review failed')
    } finally {
      setReviewing(false)
    }
  }

  if (runs.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold tracking-tight">Test Runs</h1>
        <EmptyState title="No runs this session" description="Execute a scenario in a lab to record API calls here." />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold tracking-tight">Test Runs</h1>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Run IDs</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {runGroups.map(({ runId, run }) => (
              <button
                key={runId}
                type="button"
                onClick={() => setSelected(run)}
                className={cn(
                  'w-full rounded-lg border border-border p-3 text-left hover:bg-muted/30',
                  highlightRunId === runId && 'ring-2 ring-primary/40 bg-primary/5',
                  selected?.id === runId && 'bg-muted/40',
                )}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs">{runId}</span>
                  <StatusBadge status={run.status} />
                </div>
                <p className="mt-1 text-sm">{run.scenarioLabel}</p>
                <p className="text-[10px] text-muted-foreground">{formatDate(run.startedAt)}</p>
              </button>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>API Calls</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {selected ? (
              <>
                {canResumeReview(selected) && (
                  <div className="flex flex-wrap items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 p-3 text-sm">
                    <span>Awaiting review — resume adjudication:</span>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={reviewing}
                      onClick={() => handleHistoryReview(selected, 'approve')}
                    >
                      Approve
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={reviewing}
                      onClick={() => handleHistoryReview(selected, 'reject')}
                    >
                      Reject
                    </Button>
                    <Button size="sm" variant="ghost" asChild>
                      <Link to={reviewLabPath(selected.hitlAgentId)}>Open Lab</Link>
                    </Button>
                  </div>
                )}
                <ApiCallInspector calls={selected.apiCalls} />
              </>
            ) : (
              <EmptyState title="Select a run" description="Click a run to inspect its API calls" />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
