import type { AuditLogEntry } from '@/types'

export const mockLogs: AuditLogEntry[] = [
  { timestamp: '2025-06-18T11:02:15Z', run_id: 'run_c4d88e', agent_id: 7, node: 'run_coordinator', status: 'running', latency_ms: 420, tokens: 890, cost_estimate: 0.002, case_id: 'case_001', trigger: 'fraud_anomaly_combined' },
  { timestamp: '2025-06-18T10:12:30Z', run_id: 'run_a3f91c', agent_id: 7, node: 'human_review', tool: 'escalate', status: 'interrupted', latency_ms: 12, case_id: 'case_001', trigger: 'fraud_risk_case_created' },
  { timestamp: '2025-06-18T10:12:10Z', run_id: 'run_a3f91c', agent_id: 3, node: 'assemble_evidence', tool: 'get_shap', status: 'completed', latency_ms: 85, input_ref: 'case_001', output_ref: 'evidence_bundle', case_id: 'case_001' },
  { timestamp: '2025-06-18T10:12:05Z', run_id: 'run_a3f91c', agent_id: 3, node: 'load_case', status: 'completed', latency_ms: 45, case_id: 'case_001' },
  { timestamp: '2025-06-18T09:45:20Z', run_id: 'run_b7e22d', agent_id: 4, node: 'explain', status: 'completed', latency_ms: 620, tokens: 1200, cost_estimate: 0.003, case_id: 'case_002', trigger: 'anomaly_alert_created' },
  { timestamp: '2025-06-18T09:45:05Z', run_id: 'run_b7e22d', agent_id: 4, node: 'compare_peer', status: 'completed', latency_ms: 110, case_id: 'case_002' },
  { timestamp: '2026-07-03T08:30:40Z', run_id: 'run_d9f01a', agent_id: 5, node: 'explain_variance', status: 'completed', latency_ms: 780, tokens: 1450, cost_estimate: 0.004, forecast_run_id: 'forecast_run_daily_003' } as AuditLogEntry & { forecast_run_id: string },
  { timestamp: '2026-07-03T08:30:10Z', run_id: 'run_d9f01a', agent_id: 5, node: 'load_actuals', status: 'completed', latency_ms: 95 },
  { timestamp: '2025-06-18T07:15:25Z', run_id: 'run_e2b55f', agent_id: 6, node: 'guardrail_check', status: 'completed', latency_ms: 35, case_id: 'case_001', trigger: 'case_adjudicated' },
  { timestamp: '2025-06-18T07:15:10Z', run_id: 'run_e2b55f', agent_id: 6, node: 'fill_draft', status: 'completed', latency_ms: 510, tokens: 980, cost_estimate: 0.002, case_id: 'case_001' },
  { timestamp: '2025-06-18T06:50:15Z', run_id: 'run_f8c33g', agent_id: 3, node: 'validate_output', status: 'failed', latency_ms: 18, case_id: 'case_002', trigger: 'fraud_risk_case_created' },
]
