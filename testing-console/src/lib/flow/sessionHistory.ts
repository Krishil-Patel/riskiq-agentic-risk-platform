import type { ApiCallLog, FlowPhase, SessionRunRecord } from '@/types'

export const HISTORY_KEY = 'flow_session_history'
export const HISTORY_EVENT = 'flow-history-updated'

export function loadSessionHistory(): SessionRunRecord[] {
  try {
    const raw = sessionStorage.getItem(HISTORY_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function saveSessionHistory(runs: SessionRunRecord[]): void {
  try {
    sessionStorage.setItem(HISTORY_KEY, JSON.stringify(runs.slice(0, 20)))
    window.dispatchEvent(new CustomEvent(HISTORY_EVENT))
  } catch {
    // ignore
  }
}

export function appendSessionRun(record: SessionRunRecord): void {
  const existing = loadSessionHistory()
  saveSessionHistory([record, ...existing])
}

export function patchSessionHistoryAfterReview(
  runId: string,
  reviewLog: ApiCallLog,
  status: FlowPhase,
): SessionRunRecord | null {
  const runs = loadSessionHistory()
  const index = runs.findIndex((r) => r.id === runId)
  if (index === -1) return null

  const updated: SessionRunRecord = {
    ...runs[index],
    status,
    completedAt: new Date().toISOString(),
    apiCalls: [reviewLog, ...runs[index].apiCalls],
  }
  runs[index] = updated
  saveSessionHistory(runs)
  return updated
}
