import { RefreshCw } from 'lucide-react'
import { Activity, Bot, Clock, Users } from 'lucide-react'
import { GuidedDemoCard } from '@/components/dashboard/GuidedDemoCard'
import { MetricCard } from '@/components/dashboard/MetricCard'
import { AgentFlowOverview } from '@/components/dashboard/AgentFlowOverview'
import { ActivityFeed } from '@/components/dashboard/ActivityFeed'
import { RecentRunsTable } from '@/components/dashboard/RecentRunsTable'
import { useDashboardData } from '@/hooks/useDashboardData'
import { computeDashboardKpis } from '@/data/mockDashboard'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { formatLatency } from '@/lib/utils'
import { LoadingState } from '@/components/ui/EmptyState'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export function OverviewPage() {
  const { metrics, runs, activity, loading, error, usingFallback, refresh } = useDashboardData()
  const kpis = computeDashboardKpis(metrics, runs)
  const useMock = resolveUseMock()

  if (loading) {
    return <LoadingState message="Loading dashboard…" />
  }

  return (
    <div className="mx-auto max-w-[1840px] space-y-6">
      <section className="panel-reveal stagger-1 glass-panel signal-frame relative overflow-hidden rounded-[1.6rem] p-6 md:p-8">
        <div className="absolute inset-y-0 right-0 hidden w-[32%] bg-[radial-gradient(circle_at_top_right,rgba(93,225,245,0.18),transparent_55%)] lg:block" />
        <div className="relative flex flex-wrap items-start justify-between gap-6">
          <div className="max-w-3xl">
            <p className="eyebrow text-primary">Overview</p>
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <img src="/riskiq-logo.png" alt="RiskIQ logo" className="h-14 w-14 shrink-0 rounded-[1.35rem] border border-primary/25 bg-primary/10 p-2 object-contain shadow-[0_0_28px_color-mix(in_srgb,var(--color-primary)_18%,transparent)]" />
              <h1 className="display-face normal-case text-6xl font-extrabold leading-none tracking-[0.12em] text-[var(--data-ink)] sm:text-7xl">
                RiskIQ
              </h1>
              <div className="inline-flex items-center gap-2 rounded-full border border-primary/25 bg-primary/10 px-4 py-2 text-sm font-semibold uppercase tracking-[0.16em] text-primary">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-primary shadow-[0_0_12px_color-mix(in_srgb,var(--color-primary)_70%,transparent)]" />
                Data Source {useMock ? 'Mock' : 'Live'}
              </div>
            </div>
            <p className="mt-4 max-w-2xl text-base leading-8 text-muted-foreground sm:text-lg">
              Monitor agent health, recent executions, and the current review queue from a single dashboard.
            </p>
          </div>
        </div>
      </section>

      <div className="panel-reveal stagger-2 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="eyebrow text-muted-foreground">Operations Wall</p>
          <p className="mt-1 text-base text-muted-foreground">Current signals, execution history, and approval pressure across the agent network.</p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </Button>
      </div>

      {(useMock || usingFallback) && (
        <Alert variant="info" className="panel-reveal stagger-2">
          {useMock
            ? 'Mock API mode — enable live API in Settings to use database-backed dashboard data.'
            : 'No workflow activity in the database yet — run a lab scenario to populate the dashboard.'}
        </Alert>
      )}

      {error && (
        <Alert variant="warning" className="panel-reveal stagger-2">{error}</Alert>
      )}

      <div className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-4">
        <MetricCard className="panel-reveal stagger-2" title="Active Agents" value={metrics.active_agents} subtitle={kpis.activeAgentsStatus} icon={Bot} />
        <MetricCard
          className="panel-reveal stagger-3"
          title="Test Runs Today"
          value={metrics.test_runs_today}
          trend={kpis.testRunsTrend}
          trendTone={metrics.failed_runs > 0 ? 'negative' : 'neutral'}
          subtitle={metrics.failed_runs > 0 ? `${metrics.failed_runs} failed` : undefined}
          icon={Activity}
          href="/test-runs"
        />
        <MetricCard className="panel-reveal stagger-4" title="Avg Latency" value={formatLatency(metrics.avg_latency_ms)} subtitle={`P95 ${kpis.avgLatencyP95}`} icon={Clock} />
        <MetricCard
          className="panel-reveal stagger-5"
          title="Human Review Queue"
          value={metrics.pending_approvals}
          subtitle={kpis.reviewQueueStatus}
          icon={Users}
          href="/approvals"
        />
      </div>

      <GuidedDemoCard />

      <AgentFlowOverview className="min-h-[820px]" />

      <div className="grid items-start gap-4 xl:grid-cols-2">
        <ActivityFeed events={activity} className="min-h-[620px] min-w-0" />
        <Card className="panel-reveal stagger-5 flex min-h-[620px] min-w-0 flex-col overflow-hidden">
          <CardHeader>
            <CardTitle className="text-xl">Recent Executions</CardTitle>
            <p className="text-sm text-muted-foreground">Latest runs with status, latency, outcome, and review state.</p>
          </CardHeader>
          <CardContent className="min-h-0 flex-1 pt-0">
            <RecentRunsTable runs={runs} />
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
