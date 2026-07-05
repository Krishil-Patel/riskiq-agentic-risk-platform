import { useState } from 'react'
import { Check, Copy, Expand, Braces, ListTree } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { copyToClipboard, cn } from '@/lib/utils'

type ViewMode = 'json' | 'structured'

function formatLabel(key: string): string {
  return key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}

function previewValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'string') return value.length > 80 ? `${value.slice(0, 80)}…` : value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return `[${value.length} items]`
  if (typeof value === 'object') return `{${Object.keys(value as object).length} fields}`
  return String(value)
}

function isEmptyData(data: unknown): boolean {
  if (data == null) return true
  if (typeof data === 'object' && !Array.isArray(data)) return Object.keys(data as object).length === 0
  if (Array.isArray(data)) return data.length === 0
  return false
}

function StructuredValue({ value, depth = 0 }: { value: unknown; depth?: number }) {
  if (value === null || value === undefined) {
    return <span className="text-muted-foreground italic">—</span>
  }
  if (typeof value === 'boolean') {
    return <span className={value ? 'text-success' : 'text-muted-foreground'}>{value ? 'Yes' : 'No'}</span>
  }
  if (typeof value === 'number') {
    return <span className="font-mono text-foreground">{value}</span>
  }
  if (typeof value === 'string') {
    return <span className="break-words text-foreground">{value}</span>
  }
  if (Array.isArray(value)) {
    if (value.length === 0) return <span className="text-muted-foreground italic">Empty list</span>
    return (
      <ul className="space-y-2">
        {value.map((item, i) => (
          <li key={i} className="rounded-md border border-border/60 bg-muted/20 px-3 py-2">
            <span className="mb-1 block text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
              Item {i + 1}
            </span>
            <StructuredValue value={item} depth={depth + 1} />
          </li>
        ))}
      </ul>
    )
  }
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
    if (entries.length === 0) return <span className="text-muted-foreground italic">Empty object</span>
    return (
      <dl className={cn('space-y-2', depth > 0 && 'mt-1 border-l-2 border-border/60 pl-3')}>
        {entries.map(([key, val]) => (
          <div key={key}>
            <dt className="text-[11px] font-medium text-muted-foreground">{formatLabel(key)}</dt>
            <dd className="mt-0.5 text-sm leading-relaxed">
              <StructuredValue value={val} depth={depth + 1} />
            </dd>
          </div>
        ))}
      </dl>
    )
  }
  return <span>{String(value)}</span>
}

interface DataInspectorProps {
  data: unknown
  title?: string
  collapsed?: boolean
  maxHeight?: string
  previewHeight?: string
  defaultView?: ViewMode
  className?: string
  showFullView?: boolean
}

export function DataInspector({
  data,
  title = 'Data',
  collapsed = false,
  maxHeight = 'max-h-96',
  previewHeight = 'max-h-28',
  defaultView = 'structured',
  className,
  showFullView,
}: DataInspectorProps) {
  const [open, setOpen] = useState(!collapsed)
  const [view, setView] = useState<ViewMode>(defaultView)
  const [copied, setCopied] = useState(false)
  const empty = isEmptyData(data)
  const jsonText = empty ? '' : JSON.stringify(data, null, 2)
  const fullViewEnabled = showFullView ?? open

  async function handleCopy() {
    if (!jsonText) return
    await copyToClipboard(jsonText)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const body = empty ? (
    <p className="p-3 text-xs italic text-muted-foreground">No payload</p>
  ) : view === 'json' ? (
    <pre className="overflow-auto break-words whitespace-pre-wrap p-3 font-mono text-sm leading-relaxed text-foreground/90">
      {jsonText}
    </pre>
  ) : (
    <div className="overflow-auto p-3 text-sm">
      <StructuredValue value={data} />
    </div>
  )

  const compactPreview = empty ? (
    <p className="px-3 py-2 text-xs italic text-muted-foreground">No payload</p>
  ) : view === 'json' ? (
    <pre className="overflow-hidden px-3 py-2 font-mono text-xs leading-relaxed text-foreground/80">
      {jsonText.split('\n').slice(0, 5).join('\n')}
      {jsonText.split('\n').length > 5 ? '\n…' : ''}
    </pre>
  ) : (
    <div className="space-y-1 px-3 py-2 text-xs">
      {typeof data === 'object' && data !== null && !Array.isArray(data) ? (
        Object.entries(data as Record<string, unknown>)
          .slice(0, 4)
          .map(([key, val]) => (
            <div key={key} className="flex gap-2">
              <span className="shrink-0 font-medium text-muted-foreground">{formatLabel(key)}</span>
              <span className="min-w-0 truncate text-foreground">{previewValue(val)}</span>
            </div>
          ))
      ) : (
        <span className="text-foreground">{previewValue(data)}</span>
      )}
      {typeof data === 'object' && data !== null && !Array.isArray(data) && Object.keys(data as object).length > 4 && (
        <p className="text-[10px] text-muted-foreground">+{Object.keys(data as object).length - 4} more fields</p>
      )}
    </div>
  )

  return (
    <div className={cn('relative rounded-lg border border-border bg-[var(--color-code-bg,var(--color-muted))]/40', className)}>
      <div className="flex flex-col gap-2 border-b border-border px-3 py-2">
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            className="text-xs font-medium text-muted-foreground hover:text-foreground"
            onClick={() => setOpen((o) => !o)}
          >
            {open ? 'Collapse' : 'Expand'}
          </button>
          <div className="flex flex-wrap items-center justify-end gap-1">
            {fullViewEnabled && !empty && (
              <Dialog>
                <DialogTrigger asChild>
                  <Button variant="ghost" size="sm">
                    <Expand className="h-3 w-3" />
                    Full view
                  </Button>
                </DialogTrigger>
                <DialogContent className="max-w-4xl">
                  <DialogHeader>
                    <DialogTitle>{title}</DialogTitle>
                  </DialogHeader>
                  <div className="mb-3 flex gap-2">
                    <Button size="sm" variant={view === 'structured' ? 'default' : 'secondary'} onClick={() => setView('structured')}>
                      Structured
                    </Button>
                    <Button size="sm" variant={view === 'json' ? 'default' : 'secondary'} onClick={() => setView('json')}>
                      JSON
                    </Button>
                    <Button size="sm" variant="ghost" onClick={handleCopy}>
                      {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      Copy JSON
                    </Button>
                  </div>
                  <div className="max-h-[70vh] overflow-auto rounded-lg border border-border bg-muted/20">
                    {body}
                  </div>
                </DialogContent>
              </Dialog>
            )}
            <Button variant="ghost" size="sm" onClick={handleCopy} disabled={empty}>
              {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
              Copy
            </Button>
          </div>
        </div>
        <div className="inline-flex w-full rounded-lg border border-border bg-muted/35 p-0.5 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]">
          <button
            type="button"
            className={cn(
              'inline-flex min-w-0 flex-1 items-center justify-center gap-1 rounded-md px-2 py-1 text-[10px] font-semibold transition-colors sm:px-2.5',
              view === 'structured'
                ? 'bg-primary/18 text-primary shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_18%,transparent)]'
                : 'text-muted-foreground hover:text-foreground',
            )}
            onClick={() => setView('structured')}
          >
            <ListTree className="h-3 w-3 shrink-0" />
            Structured
          </button>
          <button
            type="button"
            className={cn(
              'inline-flex min-w-0 flex-1 items-center justify-center gap-1 rounded-md px-2 py-1 text-[10px] font-semibold transition-colors sm:px-2.5',
              view === 'json'
                ? 'bg-primary/18 text-primary shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_18%,transparent)]'
                : 'text-muted-foreground hover:text-foreground',
            )}
            onClick={() => setView('json')}
          >
            <Braces className="h-3 w-3 shrink-0" />
            JSON
          </button>
        </div>
      </div>
      {open ? (
        <div className={cn('overflow-hidden', maxHeight)}>{body}</div>
      ) : (
        <div className={cn('relative overflow-hidden border-t border-border/50', previewHeight)}>
          {compactPreview}
          {!empty && (
            <div className="pointer-events-none absolute inset-x-0 bottom-0 h-6 bg-gradient-to-t from-[var(--color-code-bg,var(--color-muted))]/90 to-transparent" />
          )}
        </div>
      )}
    </div>
  )
}

export function CodeBlockInspector({ value, title = 'Payload', className }: { value: string; title?: string; className?: string }) {
  let parsed: unknown = value
  try {
    parsed = JSON.parse(value)
  } catch {
    // keep as string
  }
  if (typeof parsed === 'object' && parsed !== null) {
    return <DataInspector data={parsed} title={title} maxHeight={className?.includes('max-h') ? className : 'max-h-52'} defaultView="structured" />
  }
  return (
    <pre
      className={cn(
        'max-h-52 overflow-auto break-words whitespace-pre-wrap rounded-lg border border-border bg-[var(--color-code-bg,var(--color-muted))]/40 p-3 font-mono text-sm leading-relaxed',
        className,
      )}
    >
      {value}
    </pre>
  )
}
