import { useCallback, useEffect, useState } from 'react'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { httpApi } from '@/lib/api/httpApi'
import { mockRuns, mockActivity } from '@/data/mockRuns'
import { mockApprovals } from '@/data/mockApprovals'
import { mockDashboardMetrics } from '@/data/mockDashboard'
import type { ActivityEvent, ApprovalItem, DashboardMetrics, TestRunRecord } from '@/types'

function auditToActivity(log: {
  timestamp: string
  run_id: string
  agent_id: number
  node: string
  case_id?: string
  status: string
}): ActivityEvent {
  const caseRef = log.case_id ? ` for ${log.case_id}` : ''
  const message = `${log.node.replace(/_/g, ' ')}${caseRef}`
  const type =
    log.status === 'failed' ? 'error'
      : log.node.includes('hitl') || log.node.includes('review') ? 'warning'
        : log.status === 'completed' ? 'success'
          : 'info'
  return {
    id: log.run_id,
    timestamp: log.timestamp,
    message,
    agent_id: log.agent_id as ActivityEvent['agent_id'],
    type,
  }
}

export function useDashboardData() {
  const [metrics, setMetrics] = useState<DashboardMetrics>(mockDashboardMetrics)
  const [runs, setRuns] = useState<TestRunRecord[]>([])
  const [activity, setActivity] = useState<ActivityEvent[]>([])
  const [approvals, setApprovals] = useState<ApprovalItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [usingFallback, setUsingFallback] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    const useMock = resolveUseMock()

    if (useMock) {
      setUsingFallback(true)
      setMetrics(mockDashboardMetrics)
      setRuns(mockRuns)
      setActivity(mockActivity)
      setApprovals(mockApprovals)
      setLoading(false)
      return
    }

    try {
      const api = httpApi
      const [m, r, a, logs] = await Promise.all([
        api.getDashboardMetrics(),
        api.listRuns(),
        api.listApprovals(),
        api.listLogs({}).catch(() => []),
      ])

      setMetrics(m)
      setRuns(r)
      setApprovals(a)
      setActivity(logs.length > 0 ? logs.slice(0, 12).map(auditToActivity) : [])

      const hasLiveData = r.length > 0 || a.length > 0 || logs.length > 0
      setUsingFallback(!hasLiveData)

      if (!hasLiveData) {
        setRuns([])
        setApprovals([])
        setActivity([])
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load dashboard')
      setMetrics(mockDashboardMetrics)
      setRuns([])
      setApprovals([])
      setActivity([])
      setUsingFallback(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const pendingApprovals = approvals.filter((a) => a.status === 'pending' || a.status === 'needs_edits').length

  return {
    metrics,
    runs,
    activity,
    approvals,
    pendingApprovals,
    loading,
    error,
    usingFallback,
    refresh: load,
  }
}
