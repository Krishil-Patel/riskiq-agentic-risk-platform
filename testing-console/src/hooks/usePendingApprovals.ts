import { useEffect, useState } from 'react'
import { resolveUseMock } from '@/hooks/useApiHealth'
import { httpApi } from '@/lib/api/httpApi'
import { mockApprovals } from '@/data/mockApprovals'

export function usePendingApprovals() {
  const useMock = resolveUseMock()
  const [pendingApprovals, setPendingApprovals] = useState(0)

  useEffect(() => {
    let cancelled = false

    async function load() {
      if (useMock) {
        if (!cancelled) {
          setPendingApprovals(mockApprovals.filter((item) => item.status === 'pending' || item.status === 'needs_edits').length)
        }
        return
      }

      try {
        const approvals = await httpApi.listApprovals()
        if (!cancelled) {
          setPendingApprovals(approvals.filter((item) => item.status === 'pending' || item.status === 'needs_edits').length)
        }
      } catch {
        if (!cancelled) {
          setPendingApprovals(0)
        }
      }
    }

    void load()
    const intervalId = window.setInterval(() => {
      void load()
    }, 30000)

    return () => {
      cancelled = true
      window.clearInterval(intervalId)
    }
  }, [useMock])

  return pendingApprovals
}
