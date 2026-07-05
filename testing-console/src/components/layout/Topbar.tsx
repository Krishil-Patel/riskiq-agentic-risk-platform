import { useMemo, useState } from 'react'
import { Bell, Play, Search } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ThemeToggle } from '@/components/ui/ThemeToggle'
import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { usePendingApprovals } from '@/hooks/usePendingApprovals'
import { cn } from '@/lib/utils'

const SEARCH_ITEMS = [
  { label: 'Overview', description: 'Dashboard and current signals', to: '/' },
  { label: 'Case Investigation', description: 'Fraud, anomaly, and workflow review', to: '/labs/case-investigation' },
  { label: 'Communication', description: 'Customer communication flow', to: '/labs/communication' },
  { label: 'Forecast Explanation', description: 'Forecast variance analysis', to: '/labs/forecast' },
  { label: 'Reporting', description: 'Forecast reporting workflow', to: '/labs/reporting' },
  { label: 'Batch Control', description: 'Operations batch review', to: '/labs/operations/batch' },
  { label: 'Feature Analysis', description: 'Feature drift and publication review', to: '/labs/operations/features' },
  { label: 'Model Validation', description: 'Validation and model risk review', to: '/labs/operations/validation' },
  { label: 'Test Runs', description: 'Execution history', to: '/test-runs' },
  { label: 'Approvals', description: 'Approval queue', to: '/approvals' },
  { label: 'Cognee Memory', description: 'Memory lifecycle log', to: '/memory' },
  { label: 'Logs', description: 'Run and node logs', to: '/logs' },
  { label: 'Settings', description: 'Connection and preferences', to: '/settings' },
] as const

export function Topbar() {
  const useMock = resolveUseMock()
  const { status, health } = useApiHealth(!useMock)
  const pendingApprovals = usePendingApprovals()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)

  const statusLabel = useMock
    ? 'Mock API'
    : status === 'checking'
      ? 'Checking…'
      : status === 'connected'
        ? health?.llm_kill_switch
          ? 'Connected · Kill switch on'
          : 'Connected'
        : 'Offline'

  const statusColor = useMock
    ? 'border-border bg-muted text-muted-foreground'
    : status === 'connected'
      ? health?.llm_kill_switch
        ? 'border-warning/30 bg-warning/15 text-warning'
        : 'border-success/30 bg-success/15 text-success'
      : status === 'checking'
        ? 'border-border bg-muted text-muted-foreground'
        : 'border-destructive/30 bg-destructive/15 text-destructive'

  const searchResults = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    if (!normalized) return SEARCH_ITEMS.slice(0, 6)
    return SEARCH_ITEMS.filter((item) => {
      const haystack = `${item.label} ${item.description}`.toLowerCase()
      return haystack.includes(normalized)
    }).slice(0, 6)
  }, [query])

  function goTo(path: string) {
    navigate(path)
    setQuery('')
    setOpen(false)
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const first = searchResults[0]
    if (first) {
      goTo(first.to)
    }
  }

  return (
    <header className="panel-reveal sticky top-0 z-40 mx-4 mt-4 flex h-[4.5rem] shrink-0 items-center justify-between gap-3 rounded-[1.25rem] border border-border/80 bg-card/75 px-4 backdrop-blur md:mx-6">
      <form className="relative min-w-0 flex-1 max-w-xl" onSubmit={handleSubmit}>
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={query}
          onChange={(event) => {
            setQuery(event.target.value)
            setOpen(true)
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => window.setTimeout(() => setOpen(false), 120)}
          placeholder="Search pages, labs, and tools"
          className="h-11 border-border/70 bg-card/50 pl-10 pr-3 text-sm"
          aria-label="Search navigation"
        />
        {open && searchResults.length > 0 && (
          <div className="absolute left-0 right-0 top-[calc(100%+0.5rem)] overflow-hidden rounded-2xl border border-border/80 bg-card/95 shadow-[0_16px_40px_rgba(0,0,0,0.28)] backdrop-blur">
            {searchResults.map((item) => (
              <button
                key={item.to}
                type="button"
                onMouseDown={() => goTo(item.to)}
                className="flex w-full items-start justify-between gap-3 border-b border-border/60 px-4 py-3 text-left transition-colors last:border-b-0 hover:bg-muted/35"
              >
                <span className="min-w-0">
                  <span className="block text-base font-medium text-foreground">{item.label}</span>
                  <span className="block text-sm text-muted-foreground">{item.description}</span>
                </span>
              </button>
            ))}
          </div>
        )}
      </form>

      <div className="ml-auto flex items-center gap-2">
        <span className={cn('hidden items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.16em] shadow-[inset_0_1px_0_rgba(255,255,255,0.04)] sm:flex', statusColor)}>
          <span
            className={cn(
              'h-1.5 w-1.5 rounded-full shadow-[0_0_10px_currentColor]',
              useMock ? 'bg-muted-foreground' : status === 'connected' ? 'bg-success' : status === 'disconnected' ? 'bg-destructive' : 'bg-muted-foreground',
            )}
          />
          {statusLabel}
        </span>
        <ThemeToggle />
        <Button variant="ghost" size="icon" className="relative h-10 w-10 border border-border/70 bg-card/40" asChild>
          <Link to="/approvals" aria-label="Notifications">
            <Bell className="h-4 w-4" />
            {pendingApprovals > 0 && (
              <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full border border-background bg-destructive px-1 text-[9px] font-bold text-white shadow-[0_0_18px_color-mix(in_srgb,var(--color-destructive)_32%,transparent)]">
                {pendingApprovals}
              </span>
            )}
          </Link>
        </Button>
        <Button size="sm" className="hidden sm:flex" asChild>
          <Link to="/labs/case-investigation">
            <Play className="h-3.5 w-3.5" />
            New Test Run
          </Link>
        </Button>
      </div>
    </header>
  )
}
