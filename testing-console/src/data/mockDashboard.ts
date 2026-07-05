import type { DashboardMetrics } from '@/types'
import type { TestRunRecord } from '@/types'

export const mockDashboardMetrics: DashboardMetrics = {
  active_agents: 9,
  test_runs_today: 28,
  avg_latency_ms: 1420,
  human_review_queue: 3,
  failed_runs: 1,
  pending_approvals: 3,
}

export function computeDashboardKpis(metrics: DashboardMetrics, runs: TestRunRecord[]) {
  const completed = runs.filter((r) => r.status === 'completed').length
  const failed = runs.filter((r) => r.status === 'failed').length
  const latencies = runs.map((r) => r.latency_ms).sort((a, b) => a - b)
  const p95 = latencies.length > 0 ? latencies[Math.min(latencies.length - 1, Math.floor(latencies.length * 0.95))] : 0

  return {
    activeAgentsStatus: metrics.active_agents >= 9 ? 'All systems operational' : `${metrics.active_agents} agents online`,
    testRunsTrend: `${completed} completed · ${failed} failed`,
    avgLatencyP95: p95 > 0 ? formatLatencyShort(p95) : '2.81s',
    reviewQueueStatus: metrics.pending_approvals > 0 ? 'Requires adjudication' : 'Queue clear',
  }
}

function formatLatencyShort(ms: number): string {
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(2)}s`
}
