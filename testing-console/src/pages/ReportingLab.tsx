import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Play } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { CompactKpiStrip } from '@/components/labs/CompactKpiStrip'
import { JourneyStepper } from '@/components/journey/JourneyStepper'
import { Alert } from '@/components/ui/Alert'
import { Chip } from '@/components/ui/Chip'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { mockReports } from '@/data/mockReports'
import { AGENTS } from '@/lib/agentRegistry'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { useJourneyProgress } from '@/hooks/useJourneyProgress'
import { runReportDraft, submitReportReview } from '@/lib/api/httpClient'
import {
  getReportingSnapshot,
  saveReportingSnapshot,
} from '@/lib/flow/journeyFlowSession'
import { CogneeMemoryPanel } from '@/components/memory/CogneeMemoryPanel'
import type { ContextSource, MemoryEvent, ReportDetail } from '@/types'
import { formatLatency } from '@/lib/utils'
import { FileText, TrendingUp, BarChart3, Target } from 'lucide-react'
import type { JourneyId } from '@/data/journeys'
import { toast } from 'sonner'

type ReportingPhase = 'idle' | 'running' | 'completed' | 'interrupted'

type LocationReportingState = {
  reportId?: string
  journeyId?: JourneyId
  journeyStepId?: string
}

function reportRunLabel(report: ReportDetail): string {
  return report.horizon === 'daily'
    ? 'Daily Volume | Jul 3'
    : 'Monthly Revenue | Jun'
}

export function ReportingLab() {
  const useMock = resolveUseMock()
  const location = useLocation()
  const locationState = location.state as LocationReportingState | null
  const stateReportId = locationState?.reportId
  const journeyId = locationState?.journeyId ?? 'forecast_reporting'
  const journeyStepId = locationState?.journeyStepId ?? 'report'
  const initialReportId = stateReportId && mockReports.some((r) => r.report_id === stateReportId)
    ? stateReportId
    : mockReports[0].report_id
  const [reportId, setReportId] = useState(initialReportId)
  const [reportMeta, setReportMeta] = useState<ReportDetail>(mockReports[0])
  const [phase, setPhase] = useState<ReportingPhase>('idle')
  const [threadId, setThreadId] = useState<string | null>(null)
  const [memoryContext, setMemoryContext] = useState<string | null>(null)
  const [memoryEvents, setMemoryEvents] = useState<MemoryEvent[]>([])
  const [contextSources, setContextSources] = useState<ContextSource[]>([])
  const [reviewSubmitting, setReviewSubmitting] = useState(false)
  const restoredRef = useRef(false)
  const agent9 = AGENTS[9]
  const hasOutput = phase === 'completed' || phase === 'interrupted'

  const { journey, stepStatus } = useJourneyProgress({
    journeyId,
    scenarioId: 'forecast_large_miss',
    currentStepId: journeyStepId,
    labPath: '/labs/reporting',
    runnerPhase: phase === 'idle' ? 'idle' : phase,
  })

  useEffect(() => {
    if (restoredRef.current) return
    restoredRef.current = true
    const snapshot = getReportingSnapshot(journeyId)
    if (!snapshot) return
    setReportId(snapshot.reportId)
    setPhase(snapshot.phase)
    setThreadId(snapshot.threadId)
    setMemoryContext(snapshot.memoryContext)
    setMemoryEvents(snapshot.memoryEvents)
    setContextSources(snapshot.contextSources ?? [])
  }, [journeyId])

  const handleReportChange = useCallback((nextReportId: string) => {
    setReportId(nextReportId)
    const snapshot = getReportingSnapshot(journeyId)
    if (snapshot?.reportId === nextReportId && snapshot.phase !== 'idle') {
      setPhase(snapshot.phase)
      setThreadId(snapshot.threadId)
      setMemoryContext(snapshot.memoryContext)
      setMemoryEvents(snapshot.memoryEvents)
      setContextSources(snapshot.contextSources ?? [])
      return
    }
    setPhase('idle')
    setThreadId(null)
    setMemoryContext(null)
    setMemoryEvents([])
    setContextSources([])
  }, [journeyId])

  useEffect(() => {
    if (stateReportId && mockReports.some((r) => r.report_id === stateReportId)) {
      handleReportChange(stateReportId)
    }
  }, [handleReportChange, stateReportId])

  useEffect(() => {
    const r = mockReports.find((x) => x.report_id === reportId)
    if (r) setReportMeta(r)
  }, [reportId])

  useEffect(() => {
    if (phase === 'idle' && !threadId) return
    saveReportingSnapshot(journeyId, {
      reportId,
      phase,
      threadId,
      memoryContext,
      memoryEvents,
      contextSources,
    })
  }, [contextSources, journeyId, memoryContext, memoryEvents, phase, reportId, threadId])

  async function handleRun() {
    setPhase('running')
    try {
      if (useMock) {
        await new Promise((r) => setTimeout(r, 1500))
        setThreadId('mock-thread-9')
        setContextSources([
          {
            label: 'Current upstream explanation',
            memory_type: 'upstream_context',
            context: '{\n  "variance_summary": "Volume missed plan because weekend transaction recovery lagged the forecast baseline.",\n  "driver_ids": ["weekend_mix_shift", "bank_holiday_recovery"]\n}',
          },
          {
            label: 'Reference guidance',
            memory_type: 'reference',
            context: 'Reporting guidance requires grounded figures, explicit source lineage, and owner approval before distribution.',
          },
        ])
        setPhase('interrupted')
        toast.success('Report draft ready — reporting review required')
        return
      }
      const { response } = await runReportDraft(reportId)
      setThreadId(response.thread_id)
      setMemoryContext(response.memory_context ?? null)
      setMemoryEvents(response.memory_events ?? [])
      setContextSources(response.context_sources ?? [])
      setPhase(response.interrupted ? 'interrupted' : 'completed')
      toast.success(response.interrupted ? 'Awaiting reporting review' : 'Report completed')
    } catch (e) {
      setPhase('idle')
      toast.error(e instanceof Error ? e.message : 'Report run failed')
    }
  }

  async function handleReview(decision: 'approve' | 'reject') {
    if (reviewSubmitting) return
    if (!threadId && useMock) {
      setPhase(decision === 'approve' ? 'completed' : 'idle')
      toast.success(decision === 'approve' ? 'Report approved' : 'Report rejected')
      return
    }
    if (!threadId) return
    setReviewSubmitting(true)
    try {
      const { response } = await submitReportReview(reportId, { threadId, decision })
      setMemoryContext(response.memory_context ?? memoryContext)
      setMemoryEvents((prev) => [...(response.memory_events ?? []), ...prev])
      setContextSources(response.context_sources ?? contextSources)
      setPhase(decision === 'approve' ? 'completed' : 'idle')
      toast.success(`Report ${decision}d`)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Review failed')
    } finally {
      setReviewSubmitting(false)
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Forecast Reporting Lab</h1>
        <p className="text-sm text-muted-foreground">Forecast track — Reporting builds the narrative from Forecast Explanation outputs.</p>
        <p className="text-sm text-muted-foreground">Grounded report generation with reporting-owner review before distribution.</p>
      </div>

      <Alert variant="info">
        Reporting generates forecast report narratives from Forecast Explanation outputs. Reporting-owner approval is required before distribution.
      </Alert>

      {journey && (
        <JourneyStepper
          journey={journey}
          currentStepId={journeyStepId}
          stepStatus={stepStatus}
          journeyId={journeyId}
        />
      )}

      <div className="flex flex-wrap gap-2">
        <Chip
          label={`Source: ${reportMeta.forecast_run_id}`}
          variant="source"
        />
        <Link
          to="/labs/forecast"
          state={{
            journeyId,
            scenarioId: 'forecast_large_miss',
            journeyStepId: 'explain',
          }}
          className="text-xs text-primary hover:underline"
        >
          Back to forecast explanation →
        </Link>
      </div>

      {phase === 'interrupted' && (
        <Alert variant="warning" title="Reporting review required">
          <div className="flex flex-wrap items-center gap-2">
            <span>{reviewSubmitting ? 'Submitting review…' : 'Draft narrative ready for reporting-owner approval.'}</span>
            <Button size="sm" variant="secondary" disabled={reviewSubmitting} onClick={() => handleReview('approve')}>
              {reviewSubmitting ? 'Submitting…' : 'Approve'}
            </Button>
            <Button size="sm" variant="secondary" disabled={reviewSubmitting} onClick={() => handleReview('reject')}>
              Reject
            </Button>
          </div>
        </Alert>
      )}

      {hasOutput && (
        <CompactKpiStrip
          items={reportMeta.metrics.map((m, i) => {
            const icons = [TrendingUp, BarChart3, Target, FileText]
            const Icon = icons[i] ?? FileText
            return { label: m.label, value: m.value, icon: Icon }
          })}
        />
      )}

      <div className="grid items-stretch gap-4 xl:grid-cols-12">
        <Card className="flex h-full flex-col xl:col-span-3 xl:sticky xl:top-4">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Select Report</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 space-y-3">
            <div className="space-y-2">
              <Label>Report Run</Label>
              <Select value={reportId} onValueChange={handleReportChange}>
                <SelectTrigger className="h-auto min-h-10 text-left text-sm [&>span]:block [&>span]:min-w-0 [&>span]:truncate [&>span]:pr-2">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {mockReports.map((r) => (
                    <SelectItem key={r.report_id} value={r.report_id}>{reportRunLabel(r)}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-[11px] leading-5 text-muted-foreground">{reportMeta.title}</p>
            </div>
            <Button className="w-full" disabled={phase === 'running'} onClick={handleRun}>
              <Play className="h-4 w-4" />
              {phase === 'running' ? 'Running…' : 'Generate Report Draft'}
            </Button>

            {(phase === 'running' || hasOutput) && (
              <div className="space-y-2 border-t border-border pt-3">
                <p className="text-xs font-medium text-muted-foreground">Execution</p>
                {agent9.nodes.map((node, i) => {
                  const isReview = node === 'reporting_review'
                  const done = phase === 'completed' || (phase === 'interrupted' && i < agent9.nodes.length - 1)
                  const pendingReview = phase === 'interrupted' && isReview
                  return (
                    <div key={node} className="flex items-center justify-between rounded-md bg-muted/40 px-2.5 py-1.5 text-xs">
                      <span className="truncate font-mono">{node}{isReview ? ' (HITL)' : ''}</span>
                      <div className="flex shrink-0 items-center gap-1.5">
                        <StatusBadge status={pendingReview ? 'pending' : done ? 'completed' : phase === 'running' ? 'running' : 'queued'} />
                        <span className="text-muted-foreground">{formatLatency(250 + i * 100)}</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </CardContent>
        </Card>

        <div className="space-y-4 xl:col-span-9 xl:flex xl:h-full xl:flex-col xl:gap-4 xl:space-y-0">
          {hasOutput ? (
            <>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Key Movements</CardTitle>
                </CardHeader>
                <CardContent className="grid gap-2 sm:grid-cols-2">
                  {reportMeta.key_movements.map((m) => (
                    <div key={m.label} className="flex items-center justify-between rounded-md bg-muted/40 px-3 py-2 text-xs">
                      <span>{m.label}</span>
                      <span className={m.direction === 'up' ? 'text-success' : m.direction === 'down' ? 'text-destructive' : 'text-muted-foreground'}>
                        {m.impact}
                      </span>
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card className="xl:flex-1">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Report Narrative</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm leading-relaxed text-muted-foreground">{reportMeta.narrative}</p>
                  <div className="mt-3">
                    <p className="mb-1.5 text-xs font-medium">Sources</p>
                    <div className="flex flex-wrap gap-1.5">
                      {reportMeta.sources.map((s) => (
                        <Chip key={s} label={s} variant="source" />
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardContent className="py-8">
                <p className="text-center text-sm text-muted-foreground">
                  Select a report run and generate a draft to see key movements, narrative, and grounded sources.
                </p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Cognee Memory</CardTitle></CardHeader>
        <CardContent>
          <CogneeMemoryPanel
            loadGlobalEvents={hasOutput}
            runMemoryContexts={
              contextSources
                .filter((item) => item.context?.trim())
                .map((item) => ({
                  label: item.label,
                  memoryType: item.memory_type,
                  context: item.context ?? null,
                }))
            }
            memoryEventsFromRun={memoryEvents}
            hasRun={hasOutput}
          />
        </CardContent>
      </Card>
    </div>
  )
}
