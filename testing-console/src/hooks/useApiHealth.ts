import { useCallback, useEffect, useState } from 'react'
import { fetchHealth } from '@/lib/api/httpClient'
import type { HealthResponse } from '@/types'

export type ApiConnectionStatus = 'checking' | 'connected' | 'disconnected'

export function useApiHealth(enabled: boolean) {
  const [status, setStatus] = useState<ApiConnectionStatus>('checking')
  const [health, setHealth] = useState<HealthResponse | null>(null)

  const check = useCallback(async () => {
    if (!enabled) {
      setStatus('connected')
      setHealth({
        status: 'mock',
        db: 'mock',
        llm_kill_switch: false,
        cognee_enabled: true,
        cognee_datasets: {
          ops_runbooks: 'ops_runbooks',
          feature_catalog: 'feature_catalog',
          model_standards: 'model_standards',
          fraud_investigation: 'fraud_investigation',
          anomaly_investigation: 'anomaly_investigation',
          workflow_coordination: 'workflow_coordination',
          customer_communication: 'customer_communication',
          forecast_explanation: 'forecast_explanation',
          reporting_narrative: 'reporting_narrative',
          customer_comms_policy: 'customer_comms_policy',
          workflow_guidance: 'workflow_guidance',
          reporting_guidance: 'reporting_guidance',
        },
        cognee_recall_top_k: 2,
        cognee_seeded: true,
        cognee_seeded_count: 12,
        cognee_seeded_total: 12,
      })
      return
    }
    setStatus('checking')
    try {
      const h = await fetchHealth()
      setHealth(h)
      setStatus('connected')
    } catch {
      setHealth(null)
      setStatus('disconnected')
    }
  }, [enabled])

  useEffect(() => {
    check()
    if (!enabled) return
    const id = setInterval(check, 30000)
    return () => clearInterval(id)
  }, [check, enabled])

  return { status, health, refresh: check }
}

export function getApiModeOverride(): boolean | null {
  const v = localStorage.getItem('api_mode_mock')
  if (v === 'true') return true
  if (v === 'false') return false
  return null
}

export function setApiModeOverride(useMock: boolean) {
  localStorage.setItem('api_mode_mock', String(useMock))
}

export function resolveUseMock(): boolean {
  const override = getApiModeOverride()
  if (override !== null) return override
  return import.meta.env.VITE_USE_MOCK_API === 'true'
}
