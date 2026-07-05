import { TabbedPanel, TabbedPanelContent, TabbedPanelList, TabbedPanelTrigger } from '@/components/ui/TabbedPanel'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { CogneeMemoryPanel } from '@/components/memory/CogneeMemoryPanel'
import { EmptyState } from '@/components/ui/EmptyState'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { getTraceDetailsForCase } from '@/data/mockTraceDetails'
import type { AgentRunResult, ApiCallLog, FlowPhase } from '@/types'
import { cn, formatLatency } from '@/lib/utils'

interface TraceDetailsPanelProps {
  caseId?: string | null
  hasRun?: boolean
  phase?: FlowPhase
  output?: Record<string, unknown>
  apiCalls: ApiCallLog[]
  state?: Record<string, unknown>
  agentResults?: AgentRunResult[]
}

const TAB_SCROLL = 'mt-0'

export function TraceDetailsPanel({
  caseId,
  hasRun,
  phase,
  output,
  apiCalls,
  state,
  agentResults = [],
}: TraceDetailsPanelProps) {
  const traceCards = getTraceDetailsForCase(caseId, output, hasRun)

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-base">Trace / Details</CardTitle>
        {phase === 'running' && (
          <p className="text-xs text-info">Run in progress — trace updates when agents complete.</p>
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
                description="Select a scenario and run the investigation flow to see fraud, anomaly, and routing details."
              />
            ) : (
              traceCards.map((card) => (
                <section
                  key={card.title}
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
                  <div>
                    {typeof card.content === 'string' ? (
                      <p className={cn('max-w-full break-words text-xs leading-relaxed', card.highlight === 'high' && 'font-medium text-destructive')}>
                        {card.content}
                      </p>
                    ) : (
                      <JsonViewer data={card.content} collapsed title={card.title} maxHeight="max-h-48" defaultView="structured" />
                    )}
                  </div>
                </section>
              ))
            )}
          </TabbedPanelContent>

          <TabbedPanelContent value="memory" className={TAB_SCROLL}>
            <CogneeMemoryPanel
              lookupId={caseId}
              agentResults={agentResults}
              hasRun={Boolean(hasRun)}
            />
          </TabbedPanelContent>

          <TabbedPanelContent value="tools" className={TAB_SCROLL}>
            {apiCalls.length === 0 ? (
              <EmptyState
                title="No API calls yet"
                description="Run the flow to inspect agent HTTP requests and responses."
              />
            ) : (
              apiCalls.map((call) => (
                <div key={call.id} className="mb-3 rounded-lg border border-border p-3">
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
              <EmptyState title="No output yet" description="Final agent output JSON appears here after the flow runs." />
            )}
          </TabbedPanelContent>
        </TabbedPanel>
      </CardContent>
    </Card>
  )
}
