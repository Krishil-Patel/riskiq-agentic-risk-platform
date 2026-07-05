import type { ApiCallLog } from '@/types'
import { JsonViewer } from '@/components/ui/JsonViewer'
import { EmptyState } from '@/components/ui/EmptyState'
import { formatLatency } from '@/lib/utils'
import { AGENTS } from '@/lib/agentRegistry'

export function ApiCallInspector({ calls, output }: { calls: ApiCallLog[]; output?: Record<string, unknown> | null }) {
  return (
    <div className="space-y-4">
      <div>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">API Calls</h3>
        {calls.length === 0 ? (
          <EmptyState title="No API calls yet" description="Run a scenario to see request/response logs" />
        ) : (
          <div className="space-y-3 max-h-[50vh] overflow-y-auto">
            {[...calls].reverse().map((call) => (
              <div key={call.id} className="rounded-lg border border-border bg-card p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="rounded bg-primary/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-primary">
                    {call.method}
                  </span>
                  <span className="truncate font-mono text-[10px] text-muted-foreground">{call.url}</span>
                </div>
                <div className="mb-2 flex gap-3 text-[10px] text-muted-foreground">
                  <span>{AGENTS[call.agentId].shortName}</span>
                  <span>{formatLatency(call.latencyMs)}</span>
                  <span className={call.status >= 400 ? 'text-destructive' : 'text-success'}>HTTP {call.status}</span>
                </div>
                {call.error && <p className="mb-2 text-xs text-destructive">{call.error}</p>}
                <div className="mb-2">
                  <p className="mb-1 text-[10px] font-medium text-muted-foreground">Request</p>
                  <JsonViewer data={call.requestBody ?? {}} collapsed defaultView="structured" title="Request" maxHeight="max-h-40" />
                </div>
                <div>
                  <p className="mb-1 text-[10px] font-medium text-muted-foreground">Response</p>
                  <JsonViewer data={call.responseBody ?? {}} collapsed defaultView="structured" title="Response" maxHeight="max-h-48" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
      {output && Object.keys(output).length > 0 && (
        <div>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">Combined Output</h3>
          <JsonViewer data={output} />
        </div>
      )}
    </div>
  )
}
