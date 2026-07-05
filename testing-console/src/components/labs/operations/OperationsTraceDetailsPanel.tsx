import { TabbedPanel, TabbedPanelContent, TabbedPanelList, TabbedPanelTrigger } from '@/components/ui/TabbedPanel'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { CogneeMemoryPanel } from '@/components/memory/CogneeMemoryPanel'
import { EmptyState } from '@/components/ui/EmptyState'
import { StatusBadge } from '@/components/ui/StatusBadge'
import type { BatchScenario, FeatureScenario, ValidationScenario } from '@/data/scenarios'
import type { AgentRunResult, ApiCallLog, FlowPhase, TraceDetailCard } from '@/types'
import { cn, formatLatency } from '@/lib/utils'

interface OperationsTraceDetailsPanelProps {
  scenario: BatchScenario | FeatureScenario | ValidationScenario | null
  hasRun?: boolean
  phase?: FlowPhase
  output?: Record<string, unknown>
  apiCalls: ApiCallLog[]
  state?: Record<string, unknown>
  agentResults?: AgentRunResult[]
}

const TAB_SCROLL = 'mt-0 max-h-[600px] overflow-y-auto'

function formatLabel(key: string): string {
  return key.replace(/_/g, ' ').replace(/\b\w/g, (char) => char.toUpperCase())
}

function CompactTraceContent({ value }: { value: unknown }) {
  if (value == null) {
    return <p className="text-sm text-muted-foreground">No details</p>
  }

  if (typeof value === 'string') {
    return <p className="max-w-full break-words text-sm leading-7 text-foreground/90">{value}</p>
  }

  if (Array.isArray(value)) {
    return (
      <div className="flex flex-wrap gap-2">
        {value.map((item, index) => (
          <span
            key={`${String(item)}-${index}`}
            className="max-w-full break-all rounded-md border border-border bg-muted/20 px-2.5 py-1 text-xs text-foreground/90"
          >
            {String(item)}
          </span>
        ))}
      </div>
    )
  }

  if (typeof value === 'object') {
    return (
      <dl className="space-y-3">
        {Object.entries(value as Record<string, unknown>).map(([key, entry]) => (
          <div
            key={key}
            className="grid grid-cols-[minmax(0,140px)_minmax(0,1fr)] items-start gap-3 border-b border-border/60 pb-3 last:border-b-0 last:pb-0"
          >
            <dt className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
              {formatLabel(key)}
            </dt>
            <dd className="min-w-0">
              <CompactTraceContent value={entry} />
            </dd>
          </div>
        ))}
      </dl>
    )
  }

  return <p className="max-w-full break-words text-sm text-foreground/90">{String(value)}</p>
}

function traceCardsFromScenario(
  scenario: BatchScenario | FeatureScenario | ValidationScenario | null,
  output?: Record<string, unknown>,
  hasRun?: boolean,
): TraceDetailCard[] | null {
  if (!scenario) return null

  if (scenario.category === 'batch') {
    return [
      {
        title: 'Batch Incident',
        content: {
          execution_id: scenario.executionId,
          batch_status: output?.batch_status ?? 'failed',
          pipeline_name: output?.pipeline_name ?? 'daily_feature_and_scoring',
          review_status: output?.review_status ?? (hasRun ? 'draft_ready' : 'awaiting_run'),
        },
        highlight: 'high',
      },
      {
        title: 'Failed Controls',
        content: {
          failed_rule_ids: output?.failed_rule_ids ?? ['DQ-101', 'DQ-204', 'DQ-330'],
          total_failed_records: output?.total_failed_records ?? 2150,
          affected_datasets: output?.affected_datasets ?? ['transactions_curated', 'customer_features'],
        },
        highlight: 'medium',
      },
      {
        title: 'Root Cause',
        content:
          typeof output?.probable_root_cause === 'string'
            ? output.probable_root_cause
            : 'Late schema drift in payment enrichment introduced null-rate and key-coverage failures across the batch lineage.',
        highlight: 'high',
      },
      {
        title: 'Recommended Actions',
        content: {
          recommended_actions: output?.recommended_actions ?? [
            'Hold downstream scoring publish',
            'Backfill enrichment join keys',
            'Re-run dq_validation after source repair',
          ],
        },
      },
    ]
  }

  if (scenario.category === 'feature') {
    return [
      {
        title: 'Publication Review',
        content: {
          feature_set: scenario.featureSet,
          publication_id: scenario.publicationId,
          review_status: output?.review_status ?? (hasRun ? 'draft_ready' : 'awaiting_run'),
        },
      },
      {
        title: 'Drift Signals',
        content: {
          drifting_features: output?.drifting_features ?? ['txn_velocity_24h', 'new_device_ratio'],
          data_quality_flags: output?.data_quality_flags ?? ['null_rate_shift', 'sample_count_drop'],
        },
        highlight: 'medium',
      },
      {
        title: 'Candidate Actions',
        content: {
          candidate_features: output?.candidate_features ?? ['merchant_category_entropy'],
          recommended_actions: output?.recommended_actions ?? [
            'Approve with monitoring hold',
            'Refresh baseline after repaired batch lands',
          ],
        },
      },
      {
        title: 'Documentation Draft',
        content:
          typeof output?.documentation_md === 'string'
            ? output.documentation_md
            : 'Draft feature note pending run output.',
      },
    ]
  }

  return [
    {
      title: 'Validation Review',
      content: {
        model_version: scenario.modelVersion,
        experiment_id: scenario.experimentId,
        review_status: output?.review_status ?? (hasRun ? 'draft_ready' : 'awaiting_run'),
      },
    },
    {
      title: 'Controls',
      content: {
        passed_controls: output?.passed_controls ?? ['auc_min', 'ks_min', 'precision_at_5_min'],
        failed_controls: output?.failed_controls ?? ['psi_max'],
      },
      highlight: Array.isArray(output?.failed_controls) && output.failed_controls.length > 0 ? 'medium' : 'none',
    },
    {
      title: 'Recommendation',
      content:
        typeof output?.recommendation === 'string'
          ? output.recommendation
          : 'Conditional hold until feature drift is remediated and PSI returns within approved tolerance.',
      highlight: 'high',
    },
    {
      title: 'Evidence Pack',
      content:
        typeof output?.evidence_pack === 'string'
          ? output.evidence_pack
          : 'Evaluation metrics, thresholds, and upstream feature review references will appear after the run completes.',
    },
  ]
}

function memoryLookupId(scenario: BatchScenario | FeatureScenario | ValidationScenario | null): string | undefined {
  if (!scenario) return undefined
  if (scenario.category === 'batch') return scenario.executionId
  if (scenario.category === 'feature') return scenario.featureSet
  return scenario.modelVersion
}

export function OperationsTraceDetailsPanel({
  scenario,
  hasRun,
  phase,
  output,
  apiCalls,
  state,
  agentResults = [],
}: OperationsTraceDetailsPanelProps) {
  const traceCards = traceCardsFromScenario(scenario, output, hasRun)

  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <CardTitle className="text-base">Trace / Details</CardTitle>
        {phase === 'running' && (
          <p className="text-xs text-info">Run in progress — details update as the agent finishes each node.</p>
        )}
      </CardHeader>
      <CardContent className="pt-0">
        <TabbedPanel defaultValue="trace">
          <TabbedPanelList className="flex-wrap justify-start gap-1">
            <TabbedPanelTrigger value="trace">Trace</TabbedPanelTrigger>
            <TabbedPanelTrigger value="memory">Cognee Memory</TabbedPanelTrigger>
            <TabbedPanelTrigger value="tools">Tool Calls</TabbedPanelTrigger>
            <TabbedPanelTrigger value="state">State</TabbedPanelTrigger>
            <TabbedPanelTrigger value="output">Output JSON</TabbedPanelTrigger>
          </TabbedPanelList>

          <TabbedPanelContent value="trace" className={cn(TAB_SCROLL, 'space-y-2')}>
            {!traceCards ? (
              <EmptyState
                title="No trace yet"
                description="Select an operations scenario and run the agent to inspect grounded review details."
              />
            ) : (
              traceCards.map((card, index) => (
                <section
                  key={`${card.title}-${index}`}
                  className={cn(
                    'rounded-lg border bg-muted/10 px-4 py-4',
                    card.highlight === 'high' && 'border-destructive/30 bg-destructive/5',
                    card.highlight === 'medium' && 'border-warning/30 bg-warning/5',
                    card.highlight !== 'high' && card.highlight !== 'medium' && 'border-border',
                  )}
                >
                  <div className="mb-3 flex items-start justify-between gap-3">
                    <h3 className="text-sm font-semibold text-foreground">{card.title}</h3>
                    {card.highlight === 'high' && <StatusBadge status="failed" />}
                    {card.highlight === 'medium' && <StatusBadge status="pending" />}
                  </div>
                  <CompactTraceContent value={card.content} />
                </section>
              ))
            )}
          </TabbedPanelContent>

          <TabbedPanelContent value="memory" className={TAB_SCROLL}>
            <CogneeMemoryPanel
              lookupId={memoryLookupId(scenario)}
              agentResults={agentResults}
              hasRun={Boolean(hasRun)}
            />
          </TabbedPanelContent>

          <TabbedPanelContent value="tools" className={TAB_SCROLL}>
            {apiCalls.length === 0 ? (
              <EmptyState
                title="No API calls yet"
                description="Run the lab to inspect requests, payloads, and responses."
              />
            ) : (
              apiCalls.map((call, index) => (
                <div key={`${call.id}-${index}`} className="mb-3 rounded-lg border border-border p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-xs font-medium">{call.method} · Agent {call.agentId}</p>
                    <StatusBadge status={call.error ? 'failed' : 'completed'} />
                    <span className="text-[10px] text-muted-foreground">{formatLatency(call.latencyMs)}</span>
                  </div>
                  <p className="mt-1 break-all font-mono text-[10px] text-muted-foreground" title={call.url}>
                    {call.url}
                  </p>
                  <div className="mt-2">
                    <p className="mb-1 text-[10px] font-medium text-muted-foreground">Request</p>
                    <JsonViewer data={call.requestBody ?? {}} collapsed title="Request" maxHeight="max-h-40" defaultView="structured" />
                  </div>
                  <div className="mt-2">
                    <p className="mb-1 text-[10px] font-medium text-muted-foreground">Response</p>
                    <JsonViewer data={call.responseBody ?? {}} collapsed title="Response" maxHeight="max-h-48" defaultView="structured" />
                  </div>
                </div>
              ))
            )}
          </TabbedPanelContent>

          <TabbedPanelContent value="state" className={TAB_SCROLL}>
            {state && Object.keys(state).length > 0 ? (
              <JsonViewer data={state} maxHeight="max-h-[560px]" title="Agent State" defaultView="structured" />
            ) : (
              <EmptyState title="No state captured" description="Agent state appears here after a run completes." />
            )}
          </TabbedPanelContent>

          <TabbedPanelContent value="output" className={TAB_SCROLL}>
            {output && Object.keys(output).length > 0 ? (
              <JsonViewer data={output} maxHeight="max-h-[560px]" title="Output" defaultView="structured" />
            ) : (
              <EmptyState title="No output yet" description="Final output JSON appears here after the run finishes." />
            )}
          </TabbedPanelContent>
        </TabbedPanel>
      </CardContent>
    </Card>
  )
}
