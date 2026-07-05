import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Brain } from 'lucide-react'
import { useTheme } from '@/hooks/useTheme'
import { resolveUseMock, setApiModeOverride, useApiHealth } from '@/hooks/useApiHealth'
import { fetchMemoryStatus, resetDemoMemory, seedDemoMemory } from '@/lib/api/httpClient'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Chip } from '@/components/ui/Chip'
import { Alert } from '@/components/ui/Alert'
import { toast } from 'sonner'
import type { MemoryStatus } from '@/types'

export function Settings() {
  const { theme, setTheme } = useTheme()
  const useMock = resolveUseMock()
  const { health, refresh, status: connectionStatus } = useApiHealth(!useMock)
  const [apiModeMock, setApiModeMock] = useState(useMock)
  const [seeding, setSeeding] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [memoryStatus, setMemoryStatus] = useState<MemoryStatus | null>(null)

  useEffect(() => {
    if (useMock) {
      const seededCount = Object.keys(health?.cognee_datasets ?? {}).length
      setMemoryStatus({
        enabled: true,
        recall_top_k: 2,
        memory_context_max_chars: 4000,
        storage_path: 'mock',
        datasets: health?.cognee_datasets ?? {},
        dataset_details: {},
        seeded: true,
        seeded_count: seededCount,
        seeded_total: seededCount,
      })
      return
    }

    fetchMemoryStatus()
      .then(setMemoryStatus)
      .catch(() => setMemoryStatus(null))
  }, [health?.cognee_datasets, useMock])

  function handleApiMode(value: string) {
    const mock = value === 'mock'
    setApiModeOverride(mock)
    setApiModeMock(mock)
    window.location.reload()
  }

  async function handleSeedDemo() {
    setSeeding(true)
    try {
      if (useMock) {
        toast.success('Memory prepared')
        setMemoryStatus((prev) =>
          prev
            ? {
                ...prev,
                seeded: true,
                seeded_count: prev.seeded_total ?? Object.keys(prev.datasets).length,
              }
            : prev,
        )
        return
      }
      const result = await seedDemoMemory('case_001')
      toast.success(`Memory prepared — ${Object.keys(result).length} groups updated`)
      refresh()
      const updated = await fetchMemoryStatus()
      setMemoryStatus(updated)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Seed failed')
    } finally {
      setSeeding(false)
    }
  }

  async function handleResetDemo() {
    setResetting(true)
    try {
      if (useMock) {
        toast.success('Memory reset')
        setMemoryStatus((prev) => (prev ? { ...prev, seeded: false, seeded_count: 0 } : prev))
        return
      }
      const result = await resetDemoMemory()
      toast.success(`Memory reset — ${result.forgotten_count ?? 0} entries cleared`)
      refresh()
      const updated = await fetchMemoryStatus()
      setMemoryStatus(updated)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Reset failed')
    } finally {
      setResetting(false)
    }
  }

  const cogneeEnabled = health?.cognee_enabled ?? (useMock ? true : false)
  const seededCount = memoryStatus?.seeded_count ?? 0
  const seededTotal = memoryStatus?.seeded_total ?? Object.keys(memoryStatus?.datasets ?? {}).length
  const runtimeSeededCount = memoryStatus?.runtime_seeded_count ?? 0
  const runtimeSeededTotal = memoryStatus?.runtime_seeded_total ?? 0
  const memoryUnavailable = !useMock && (connectionStatus !== 'connected' || memoryStatus === null)
  const isSeeded = seededTotal > 0 && seededCount >= seededTotal
  const seedProgress = seededTotal > 0 ? Math.min(100, Math.round((seededCount / seededTotal) * 100)) : 0
  const seedRemaining = Math.max(0, seededTotal - seededCount)
  const hasPartialSeed = seededCount > 0 && seedRemaining > 0
  const seedActionLabel = isSeeded ? 'Prepared' : hasPartialSeed ? 'Finish preparing' : 'Prepare memory'

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-sm text-muted-foreground">Connection mode, memory readiness, and display preferences</p>
      </div>

      <Card className="max-w-lg">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Brain className="h-4 w-4 text-info" />
            Memory readiness
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Alert
            variant={memoryUnavailable ? 'warning' : isSeeded ? 'success' : 'info'}
            title={memoryUnavailable ? 'Memory status unavailable' : isSeeded ? 'Ready' : 'Preparation required'}
          >
            {memoryUnavailable
              ? 'Memory readiness could not be loaded from the connected service.'
              : isSeeded
                ? 'Memory context is ready.'
                : hasPartialSeed
                  ? 'Memory context is partially prepared. Finish preparation to complete the available context.'
                  : 'Prepare memory context before starting the workflow.'}
          </Alert>

          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm">Cognee</span>
            <StatusBadge status={memoryUnavailable ? 'warning' : cogneeEnabled ? 'success' : 'queued'} />
            {cogneeEnabled && health?.cognee_recall_top_k != null && (
              <Chip label={`window ${health.cognee_recall_top_k}`} variant="template" />
            )}
          </div>

          {memoryUnavailable ? (
            <p className="text-xs text-muted-foreground">
              Connect the backend and reload this page to view preparation progress.
            </p>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-muted-foreground">
                <span>Preparation progress</span>
                <span>
                  {seededCount} / {seededTotal} memory groups ready
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full border border-border bg-muted">
                <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${seedProgress}%` }} />
              </div>
              <p className="text-xs text-muted-foreground">
                {seedRemaining > 0
                  ? `${seedRemaining} memory group${seedRemaining === 1 ? '' : 's'} still need preparation.`
                  : 'No preparation work remains.'}
              </p>
              {runtimeSeededTotal > 0 && (
                <p className="text-xs text-muted-foreground">
                  Runtime memory: {runtimeSeededCount} / {runtimeSeededTotal} groups fill in later from approved workflow outcomes.
                </p>
              )}
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" disabled={memoryUnavailable || isSeeded || seeding} onClick={handleSeedDemo}>
              {seeding ? 'Seeding…' : seedActionLabel}
            </Button>
            {isSeeded && !memoryUnavailable ? (
              <Button variant="secondary" asChild>
                <Link to="/" state={{ journeyId: 'operations_mlops' }}>
                  Continue
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            ) : (
              <Button variant="secondary" disabled>
                Continue
              </Button>
            )}
            <Button variant="secondary" disabled={memoryUnavailable || resetting} onClick={handleResetDemo}>
              {resetting ? 'Resetting…' : 'Reset memory'}
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">
            Prepares or clears the available memory context for the current workflow.
          </p>
        </CardContent>
      </Card>

      <Card className="max-w-lg">
        <CardHeader><CardTitle>Configuration</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label>Theme</Label>
            <Select value={theme} onValueChange={(v) => setTheme(v as 'light' | 'dark')}>
              <SelectTrigger className="mt-1"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="light">Light</SelectItem>
                <SelectItem value="dark">Dark</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label>API Mode</Label>
            <Select value={apiModeMock ? 'mock' : 'live'} onValueChange={handleApiMode}>
              <SelectTrigger className="mt-1"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="live">Connected service</SelectItem>
                <SelectItem value="mock">Sample data</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Button variant="secondary" onClick={() => window.location.reload()}>Reload app</Button>
        </CardContent>
      </Card>
    </div>
  )
}
