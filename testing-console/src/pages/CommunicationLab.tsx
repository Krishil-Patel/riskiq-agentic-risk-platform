  import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Mail, MessageSquare, Phone, Play, Smartphone } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label, Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert } from '@/components/ui/Alert'
import { Chip } from '@/components/ui/Chip'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { EmptyState } from '@/components/ui/EmptyState'
import { ScenarioPicker } from '@/components/flow/ScenarioPicker'
import { JourneyStepper } from '@/components/journey/JourneyStepper'
import { useLabRunner } from '@/hooks/useLabRunner'
import { useJourneyProgress } from '@/hooks/useJourneyProgress'
import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { fetchCustomerDraft, dispatchCustomerMessage } from '@/lib/api/httpClient'
import { mapAgentCommOutput, mapApiCommDraft } from '@/lib/communicationMappers'
import { buildAllChannelDrafts, previewDraftForChannel } from '@/lib/communication/channelDrafts'
import { getAgentOutput } from '@/lib/runOutput'
import {
  communicationChannels,
  templateLabel,
} from '@/data/mockCommunication'
import { AGENTS } from '@/lib/agentRegistry'
import type { CommunicationScenario } from '@/data/scenarios'
import { formatLatency } from '@/lib/utils'
import type { CommunicationChannel, CustomerDraft, DispatchResult } from '@/types'
import { NextStepNotice } from '@/components/journey/NextStepNotice'

const CogneeMemoryPanel = lazy(() =>
  import('@/components/memory/CogneeMemoryPanel').then((module) => ({ default: module.CogneeMemoryPanel })),
)

export function CommunicationLab() {
  const useMock = resolveUseMock()
  const { status } = useApiHealth(!useMock)
  const apiDisconnected = !useMock && status === 'disconnected'
  const lab = useLabRunner('communication', apiDisconnected)
  const {
    runner,
    selectedId,
    journeyId,
    journeyStepId,
    adjudicationComplete,
    adjudicationPreflight,
    adjudicationInfo,
    commBlocked,
    runDisabled,
    handleSelect,
    handleRun,
    handleReview,
    commScenario,
  } = lab

  const currentStepId = journeyStepId ?? 'communicate'
  const { journey, stepStatus } = useJourneyProgress({
    journeyId: journeyId ?? 'fraud_case_lifecycle',
    scenarioId: selectedId,
    currentStepId,
    labPath: '/labs/communication',
    runnerPhase: runner.phase,
    adjudicationComplete,
    adjudicationPreflight,
  })

  const [channel, setChannel] = useState<CommunicationChannel>('email')
  const [apiDraft, setApiDraft] = useState<CustomerDraft | null>(null)
  const [dispatching, setDispatching] = useState(false)
  const [dispatchResults, setDispatchResults] = useState<Partial<Record<CommunicationChannel, DispatchResult>>>({})
  const [recipientEmail, setRecipientEmail] = useState('')
  const [recipientPhone, setRecipientPhone] = useState('')
  const [recipientInApp, setRecipientInApp] = useState('')
  const [nextStepOpen, setNextStepOpen] = useState(false)
  const completedRef = useRef(false)
  const agent6 = AGENTS[6]
  const scenario = commScenario as CommunicationScenario | null
  const showDraft = runner.phase === 'completed' || runner.phase === 'interrupted'
  const hitlNodes = new Set(['business_approval'])
  const agent6Output = getAgentOutput(runner.runResult, 6)
  const selectedTemplateId = agent6Output?.template_id as string | undefined
  const draftApproved = runner.phase === 'completed'

  useEffect(() => {
    if (draftApproved && !completedRef.current) {
      setNextStepOpen(true)
    }
    completedRef.current = draftApproved
  }, [draftApproved])

  useEffect(() => {
    setRecipientEmail('')
    setRecipientPhone('')
    setRecipientInApp('')
    setDispatchResults({})
  }, [scenario?.caseId])

  useEffect(() => {
    if (!showDraft || !scenario?.caseId || useMock) {
      setApiDraft(null)
      return
    }

    let cancelled = false
    fetchCustomerDraft(scenario.caseId)
      .then((data) => {
        if (!cancelled) setApiDraft(mapApiCommDraft(data, scenario.caseId))
      })
      .catch(() => {
        if (!cancelled) setApiDraft(null)
      })

    return () => {
      cancelled = true
    }
  }, [showDraft, scenario?.caseId, useMock, runner.phase, runner.runResult])

  const baseDraft = useMemo(() => {
    if (!showDraft) return null
    if (apiDraft) return apiDraft
    if (agent6Output) return mapAgentCommOutput(agent6Output, draftApproved, scenario?.caseId)
    return null
  }, [agent6Output, apiDraft, draftApproved, scenario?.caseId, showDraft])

  const channelDrafts = useMemo(() => {
    if (!baseDraft || !scenario?.caseId) return null
    return buildAllChannelDrafts(baseDraft, scenario.caseId, selectedTemplateId)
  }, [baseDraft, scenario?.caseId, selectedTemplateId])

  const activeDraft = useMemo(() => {
    if (channelDrafts) return channelDrafts[channel]
    if (scenario?.caseId && selectedTemplateId) {
      return previewDraftForChannel(channel, scenario.caseId, selectedTemplateId)
    }
    return null
  }, [channel, channelDrafts, scenario?.caseId, selectedTemplateId])

  const dispatchRecipient = useMemo(() => {
    if (channel === 'email') return recipientEmail.trim()
    if (channel === 'sms' || channel === 'callback_script') return recipientPhone.trim()
    return recipientInApp.trim()
  }, [channel, recipientEmail, recipientInApp, recipientPhone])

  const previewDraft = useMemo(() => {
    if (!activeDraft) return null
    if (!dispatchRecipient) return activeDraft
    return { ...activeDraft, to: dispatchRecipient }
  }, [activeDraft, dispatchRecipient])

  const recipientValid = useMemo(() => {
    if (!dispatchRecipient) return false
    if (channel === 'email') return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(dispatchRecipient)
    if (channel === 'sms' || channel === 'callback_script') {
      const digits = dispatchRecipient.replace(/\D/g, '')
      return digits.length >= 10
    }
    return dispatchRecipient.length >= 2
  }, [channel, dispatchRecipient])

  const apiChannel: 'email' | 'sms' =
    channel === 'sms' ? 'sms' : 'email'

  async function handleDispatch() {
    if (!draftApproved || !activeDraft || !scenario?.caseId || !recipientValid) {
      if (!recipientValid) toast.error('Enter a valid recipient before dispatch')
      return
    }
    setDispatching(true)
    try {
      if (useMock) {
        await new Promise((r) => setTimeout(r, 600))
        const mockResult: DispatchResult = {
          status: channel === 'callback_script' ? 'queued' : 'sent',
          channel,
          case_id: scenario.caseId,
          recipient: dispatchRecipient,
          mode: channel === 'sms' ? 'sms_email_gateway' : channel === 'email' ? 'smtp' : `${channel}_queue`,
          dispatched_at: new Date().toISOString(),
          smtp_configured: false,
        }
        setDispatchResults((prev) => ({ ...prev, [channel]: mockResult }))
        toast.success(
          channel === 'callback_script'
            ? 'Callback queued for outbound dial'
            : `${channel} dispatch recorded (configure Gmail SMTP in .env for live send)`,
        )
        return
      }

      const { data } = await dispatchCustomerMessage(scenario.caseId, {
        channel,
        recipient: dispatchRecipient,
        subject: activeDraft.subject || null,
        body: activeDraft.body,
        sender: activeDraft.from,
      })
      setDispatchResults((prev) => ({ ...prev, [channel]: data }))
      const modeLabel =
        data.mode === 'smtp' || data.mode === 'sms_email_gateway'
          ? 'sent via SMTP'
          : data.mode === 'outbox'
            ? 'saved to outbox (set SMTP_HOST for live send)'
            : data.status
      toast.success(`${channel} ${modeLabel}`)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Dispatch failed')
    } finally {
      setDispatching(false)
    }
  }

  const dispatchLabel: Record<CommunicationChannel, string> = {
    email: 'Send email',
    sms: 'Send SMS',
    in_app: 'Publish in-app',
    callback_script: 'Queue callback',
  }

  const channelIcons: Record<CommunicationChannel, typeof Mail> = {
    email: Mail,
    sms: MessageSquare,
    in_app: Smartphone,
    callback_script: Phone,
  }

  return (
    <div className="space-y-4">
      <NextStepNotice
        open={nextStepOpen}
        onDismiss={() => setNextStepOpen(false)}
        title="Communication approved"
        description="Customer communication is ready. Continue to forecast explanation to complete the connected July 3 operating sequence."
        ctaLabel="Continue to forecast explanation"
        to="/labs/forecast"
        state={{
          journeyId: 'forecast_reporting',
          scenarioId: 'forecast_large_miss',
          journeyStepId: 'explain',
        }}
      />

      <div>
        <h1 className="text-2xl font-bold tracking-tight">Customer Communication Lab</h1>
        <p className="text-sm text-muted-foreground">Fraud detection track — Customer Communication after Workflow Coordination approval.</p>
      </div>

      <Alert variant="info" title="Post-adjudication trigger">
        Customer Communication reads the adjudicated workflow draft and selects an approved template automatically — you choose channel and language only.
      </Alert>

      {journey && (
        <JourneyStepper
          journey={journey}
          currentStepId={currentStepId}
          stepStatus={stepStatus}
          journeyId={journeyId ?? 'fraud_case_lifecycle'}
        />
      )}

      {useMock && (
        <Alert variant="warning">
          Mock mode bypasses adjudication preflight. Live API enforces approved Workflow Coordination output before communication.
        </Alert>
      )}

      {adjudicationPreflight === 'loading' && (
        <Alert variant="info">Checking adjudication status for {scenario?.caseId ?? 'case'}…</Alert>
      )}

      {adjudicationPreflight === 'approved' && adjudicationInfo?.approved && (
        <Alert variant="success">
          Adjudication approved for {adjudicationInfo.case_id} — Customer Communication will infer the template from workflow context.
        </Alert>
      )}

      {commBlocked && adjudicationPreflight === 'missing' && (
        <Alert variant="error">
          <div className="flex flex-wrap items-center gap-2">
            <span>No adjudication found. Run a case scenario and approve Workflow Coordination first.</span>
            <Button size="sm" variant="secondary" asChild>
              <Link
                to="/labs/case-investigation"
                state={{
                  journeyId: journeyId ?? 'fraud_case_lifecycle',
                  scenarioId: 'tier3_velocity_spike',
                  journeyStepId: 'investigate',
                }}
              >
                Case Investigation
              </Link>
            </Button>
          </div>
        </Alert>
      )}

      {commBlocked && adjudicationPreflight === 'not_approved' && (
        <Alert variant="error">
          Case not approved for communication (status: {adjudicationInfo?.review_status ?? 'unknown'}).
        </Alert>
      )}

      {commBlocked && adjudicationPreflight === 'error' && (
        <Alert variant="error">Could not verify adjudication status.</Alert>
      )}

      {runner.phase === 'interrupted' && (
        <Alert variant="warning" title="Business approval required">
          <div className="flex flex-wrap items-center gap-2">
            <span>{runner.reviewSubmitting ? 'Submitting review…' : 'Draft pending business owner review'}</span>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('approve')}>
              {runner.reviewSubmitting ? 'Submitting…' : 'Approve'}
            </Button>
            <Button size="sm" variant="secondary" disabled={runner.reviewSubmitting} onClick={() => handleReview('reject')}>
              Reject
            </Button>
          </div>
        </Alert>
      )}

      <div className="grid items-stretch gap-4 xl:grid-cols-12">
        <div className="min-w-0 xl:col-span-4 xl:flex">
          <Card className="h-full min-w-0 w-full">
            <CardHeader><CardTitle className="text-base">Message Configuration</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <ScenarioPicker selectedId={selectedId} onSelect={handleSelect} track="communication-only" />

              <div className="space-y-2">
                <Label>Template selection</Label>
                <div className="rounded-lg border border-border bg-muted/30 px-3 py-2 text-xs">
                  {selectedTemplateId ? (
                    <div className="space-y-1">
                      <p className="font-medium">Agent-selected template</p>
                      <Chip label={templateLabel(selectedTemplateId)} variant="template" />
                      <p className="text-muted-foreground">Inferred from adjudication outcome and contact reason during preflight.</p>
                    </div>
                  ) : (
                    <p className="text-muted-foreground">
                      Template is chosen by Customer Communication after reading the workflow draft — not configured manually.
                    </p>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <Label>Channel</Label>
                <div className="flex flex-wrap gap-1.5">
                  {communicationChannels.map((c) => (
                    <Chip
                      key={c.id}
                      label={c.label}
                      variant="channel"
                      selected={channel === c.id}
                      onClick={() => setChannel(c.id)}
                    />
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <Label>Language</Label>
                <Select defaultValue="en">
                  <SelectTrigger className="text-sm"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="en">English</SelectItem>
                    <SelectItem value="es">Spanish</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <Button
                className="w-full"
                disabled={runDisabled}
                onClick={() =>
                  handleRun({
                    commOptions: {
                      channel: apiChannel,
                      language: 'en',
                    },
                  })
                }
              >
                <Play className="h-4 w-4" />
                {runner.phase === 'running' ? 'Running…' : 'Generate Draft'}
              </Button>
            </CardContent>
          </Card>
        </div>

        <div className="min-w-0 space-y-4 xl:col-span-4 xl:flex xl:h-full xl:flex-col xl:gap-4 xl:space-y-0">
          <Card className="min-w-0 xl:min-h-[30rem]">
            <CardHeader><CardTitle className="text-base">Execution Flow</CardTitle></CardHeader>
            <CardContent className="space-y-2">
              {agent6.nodes.map((node, i) => {
                const isHitl = hitlNodes.has(node)
                const isSelect = node === 'select_template'
                const done = runner.phase === 'completed' || (runner.phase === 'interrupted' && !isHitl)
                const active = runner.phase === 'running' && (isSelect ? i <= 1 : i === 2)
                return (
                  <div key={node} className="flex items-center justify-between gap-2 rounded-md bg-muted/40 px-3 py-2 text-xs">
                    <span className="min-w-0 break-all font-mono">
                      {node}{isHitl ? ' (HITL)' : ''}{isSelect ? ' (agentic)' : ''}
                    </span>
                    <div className="flex shrink-0 items-center gap-2">
                      <StatusBadge status={done ? 'completed' : active ? 'running' : isHitl && runner.phase === 'interrupted' ? 'pending' : 'queued'} />
                      <span className="text-muted-foreground">{formatLatency(150 + i * 70)}</span>
                    </div>
                  </div>
                )
              })}
            </CardContent>
          </Card>

          <Card className="min-w-0 xl:min-h-[30rem]">
            <CardHeader><CardTitle className="text-base">Draft Message Preview</CardTitle></CardHeader>
            <CardContent>
              {previewDraft && (showDraft || selectedTemplateId) ? (
                <div className="rounded-lg border border-border bg-card p-4">
                  <div className="space-y-2 border-b border-border pb-3 text-xs">
                    <p className="truncate"><span className="text-muted-foreground">From:</span> {previewDraft.from}</p>
                    <p className="truncate">
                      <span className="text-muted-foreground">To:</span>{' '}
                      {dispatchRecipient || (
                        <span className="italic text-warning">enter recipient below before sending</span>
                      )}
                    </p>
                    {previewDraft.subject ? <p className="font-medium">{previewDraft.subject}</p> : null}
                    <div className="flex flex-wrap gap-1.5">
                      <Chip label={channel} variant="channel" />
                      {selectedTemplateId && <Chip label={templateLabel(selectedTemplateId)} variant="template" />}
                    </div>
                  </div>
                  <pre className="mt-3 max-h-48 overflow-y-auto whitespace-pre-wrap font-sans text-xs leading-relaxed text-muted-foreground">{previewDraft.body}</pre>
                  <p className="mt-3 border-t border-border pt-3 text-[10px] text-muted-foreground">{previewDraft.footer}</p>
                </div>
              ) : (
                <EmptyState title="No draft yet" description="Generate a draft — Customer Communication will select the template from adjudication context." />
              )}
            </CardContent>
          </Card>
        </div>

        <div className="min-w-0 space-y-4 xl:col-span-4">
          <div className="min-w-0 space-y-4">
            <Card className="min-w-0 xl:min-h-[15.75rem]">
              <CardHeader><CardTitle className="text-base">Compliance Checklist</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                {(activeDraft?.compliance ?? []).map((item) => (
                  <div key={item.label} className="flex items-center justify-between gap-2 text-xs">
                    <span className="min-w-0 flex-1">{item.label}</span>
                    <StatusBadge status={item.passed ? 'success' : 'failed'} />
                  </div>
                ))}
                {!activeDraft && (
                  <p className="text-xs text-muted-foreground">Checklist populates after draft generation.</p>
                )}
              </CardContent>
            </Card>

            <Card className="min-w-0 xl:min-h-[11.5rem]">
              <CardHeader className="pb-2"><CardTitle className="text-sm">Business Approval</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                <StatusBadge status={runner.phase === 'interrupted' ? 'pending' : draftApproved ? 'approved' : showDraft ? 'pending' : 'queued'} />
                <p className="text-xs text-muted-foreground">
                  {runner.phase === 'interrupted'
                    ? 'Awaiting business owner sign-off'
                    : draftApproved
                      ? 'Business owner approved — draft ready for dispatch'
                      : showDraft
                        ? 'Draft generated'
                        : 'Not started'}
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="min-w-0 space-y-4">
            <Card className="min-w-0 xl:min-h-[18rem]">
              <CardHeader className="pb-2"><CardTitle className="text-sm">Dispatch</CardTitle></CardHeader>
              <CardContent className="space-y-3 xl:flex xl:min-h-[14.5rem] xl:flex-col">
                <StatusBadge
                  status={
                    dispatchResults[channel]
                      ? 'success'
                      : draftApproved
                        ? 'pending'
                        : 'queued'
                  }
                />

                {draftApproved && (
                  <div className="space-y-2">
                    {channel === 'email' && (
                      <>
                        <Label htmlFor="recipient-email">Send email to</Label>
                        <Input
                          id="recipient-email"
                          type="email"
                          placeholder="you@example.com"
                          value={recipientEmail}
                          onChange={(e) => setRecipientEmail(e.target.value)}
                          disabled={Boolean(dispatchResults[channel])}
                        />
                      </>
                    )}
                    {(channel === 'sms' || channel === 'callback_script') && (
                      <>
                        <Label htmlFor="recipient-phone">
                          {channel === 'sms' ? 'Send SMS to' : 'Callback number'}
                        </Label>
                        <Input
                          id="recipient-phone"
                          type="tel"
                          placeholder="+1 555 123 4567"
                          value={recipientPhone}
                          onChange={(e) => setRecipientPhone(e.target.value)}
                          disabled={Boolean(dispatchResults[channel])}
                        />
                      </>
                    )}
                    {channel === 'in_app' && (
                      <>
                        <Label htmlFor="recipient-inapp">In-app user ID</Label>
                        <Input
                          id="recipient-inapp"
                          type="text"
                          placeholder="customer username or entity ID"
                          value={recipientInApp}
                          onChange={(e) => setRecipientInApp(e.target.value)}
                          disabled={Boolean(dispatchResults[channel])}
                        />
                      </>
                    )}
                    {!recipientValid && dispatchRecipient && (
                      <p className="text-[10px] text-destructive">Enter a valid {channel === 'email' ? 'email address' : 'phone number'}.</p>
                    )}
                  </div>
                )}

                <p className="text-xs text-muted-foreground">
                  {dispatchResults[channel]
                    ? `Dispatched to ${dispatchResults[channel]?.recipient} via ${dispatchResults[channel]?.mode ?? 'unknown'}`
                    : draftApproved
                      ? recipientValid
                        ? `Ready to ${dispatchLabel[channel].toLowerCase()} to ${dispatchRecipient}`
                        : 'Enter the recipient address or number below'
                      : 'Approve the draft before dispatch'}
                </p>
                {dispatchResults[channel]?.sms_gateway_address && (
                  <p className="text-[10px] text-muted-foreground">
                    SMS gateway: {dispatchResults[channel]?.sms_gateway_address}
                  </p>
                )}
                {dispatchResults[channel]?.path && (
                  <p className="break-all text-[10px] text-muted-foreground">
                    Outbox: {dispatchResults[channel]?.path}
                  </p>
                )}
                <Button
                  className="w-full xl:mt-auto"
                  size="sm"
                  disabled={!draftApproved || !activeDraft || !recipientValid || dispatching || Boolean(dispatchResults[channel])}
                  onClick={handleDispatch}
                >
                  {(() => {
                    const Icon = channelIcons[channel]
                    return <Icon className="h-4 w-4" />
                  })()}
                  {dispatching ? 'Sending…' : dispatchResults[channel] ? 'Sent' : dispatchLabel[channel]}
                </Button>
              </CardContent>
            </Card>

            <Card className="min-w-0 xl:min-h-[12.5rem]">
              <CardHeader className="pb-2"><CardTitle className="text-sm">Dispatch Status</CardTitle></CardHeader>
              <CardContent className="space-y-2 xl:flex xl:min-h-[8.5rem] xl:flex-col">
                <StatusBadge status={draftApproved ? 'success' : 'queued'} />
                <p className="text-xs text-muted-foreground xl:mt-auto">
                  {draftApproved ? 'Business approved — dispatch enabled per channel' : 'Not sent — draft only until approved'}
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Cognee Memory</CardTitle></CardHeader>
        <CardContent>
          {showDraft ? (
            <Suspense fallback={<EmptyState title="Loading memory" description="Preparing memory context for this draft." />}>
              <CogneeMemoryPanel
                lookupId={scenario?.caseId}
                agentResults={runner.runResult?.agents}
                hasRun={showDraft}
              />
            </Suspense>
          ) : (
            <EmptyState
              title="No memory context yet"
              description="Generate or resume a draft to load related memory for this communication flow."
            />
          )}
        </CardContent>
      </Card>
    </div>
  )
}
