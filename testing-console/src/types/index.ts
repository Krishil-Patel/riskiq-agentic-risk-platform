export type RunStatus = 'completed' | 'running' | 'failed' | 'pending' | 'interrupted'

export type AgentId = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9
export type TriggerType =
  | 'dq_batch_failure'
  | 'feature_store_published'
  | 'feature_drift_breach'
  | 'candidate_model_evaluated'
  | 'fraud_risk_case_created'
  | 'anomaly_alert_created'
  | 'fraud_anomaly_combined'
  | 'forecast_produced'
  | 'case_adjudicated'
  | 'customer_contact_required'

export type Horizon = 'daily' | 'monthly'
export type CommunicationChannel = 'email' | 'sms' | 'in_app' | 'callback_script'
export type ApprovalDecision = 'approve' | 'reject' | 'revise' | 'request_changes'
export type ApprovalType =
  | 'ops_review'
  | 'ml_review'
  | 'model_risk_review'
  | 'analyst_adjudication'
  | 'customer_communication'
  | 'escalation_approval'
  | 'reporting_review'
export type RiskLevel = 'low' | 'medium' | 'high' | 'critical'

export interface CaseSummary {
  case_id: string
  entity_id: string
  risk_tier: string
  case_status: string
  fraud_score: number
  anomaly_score: number
  evidence_status: string
  customer_name?: string
}

export interface CaseDetail extends CaseSummary {
  batch_execution_id: string
  sla_due_at: string
  sla_tier: string
  assigned_queue?: string
  customer_email?: string
  transactions: Array<{ txn_id: string; amount: number; channel: string; device_id: string; txn_ts: string }>
  rule_hits: Array<{ rule_id: string; rule_name: string; severity: string; description?: string }>
  anomalies: Array<{ alert_id: string; feature: string; observed_value: number; expected_min?: number; expected_max?: number }>
  shap: Record<string, number | null>
}

export interface ForecastRunSummary {
  forecast_run_id: string
  batch_execution_id?: string
  horizon: Horizon
  metric: string
  unit: string
  status: string
  produced_at: string
}

export interface ForecastPoint {
  period: string
  forecast_value: number
  actual_value?: number
}

export interface ForecastDriver {
  driver_id: string
  driver_name: string
  attributed_variance: number
  attribution_pct: number
  rank: number
}

export interface ForecastDetail extends ForecastRunSummary {
  forecast_points: ForecastPoint[]
  actuals: Array<{ period: string; actual_value: number; reconciliation_status: string }>
  drivers: ForecastDriver[]
  variance_pct: number
  mae: number
  top_driver: string
  drift_detected: boolean
  narrative: string
  sources: string[]
}

export interface PipelineNodeResult {
  node: string
  status: RunStatus
  latency_ms: number
  tools?: string[]
  output_preview?: string
}

export interface AgentRunResult {
  agent_id: AgentId
  status: RunStatus
  nodes: PipelineNodeResult[]
  output?: Record<string, unknown>
  memory_context?: string | null
  memory_influence_summary?: string | null
  memory_events?: MemoryEvent[]
  context_sources?: ContextSource[]
}

export interface RunResult {
  run_id: string
  thread_id: string
  trigger: TriggerType
  status: RunStatus
  latency_ms: number
  started_at: string
  agents: AgentRunResult[]
  state?: Record<string, unknown>
  output?: Record<string, unknown>
  interrupted?: boolean
  review_status?: string
  approval_required?: boolean
  error?: string
}

export interface TestRunRecord {
  run_id: string
  trigger: TriggerType
  agents: number[]
  status: RunStatus
  latency_ms: number
  started_at: string
  outcome: string
  approval_required: boolean
  case_id?: string
  forecast_run_id?: string
}

export interface ApprovalItem {
  id: string
  case_id: string
  agent_id: AgentId
  approval_type: ApprovalType
  risk_level: RiskLevel
  status: 'pending' | 'approved' | 'rejected' | 'needs_edits'
  created_at: string
  summary: string
  agent_output: Record<string, unknown>
  evidence?: Record<string, unknown>
  audit_trail: Array<{ timestamp: string; action: string; actor: string }>
}

export interface AuditLogEntry {
  timestamp: string
  run_id: string
  agent_id: AgentId
  node: string
  tool?: string
  status: RunStatus
  latency_ms: number
  tokens?: number
  cost_estimate?: number
  input_ref?: string
  output_ref?: string
  case_id?: string
  trigger?: TriggerType
}

export interface ActivityEvent {
  id: string
  timestamp: string
  message: string
  agent_id?: AgentId
  type: 'info' | 'success' | 'warning' | 'error'
}

export interface HealthResponse {
  status: string
  db: string
  llm_kill_switch: boolean
  cognee_enabled?: boolean
  cognee_datasets?: Record<string, string>
  cognee_recall_top_k?: number
  system_root_directory?: string
  cognee_seeded?: boolean
  cognee_seeded_count?: number
  cognee_seeded_total?: number
}

export interface MemoryEvent {
  id: string
  timestamp: string
  case_id: string
  event_type: string
  status: string
  result_count?: number
  run_id?: string
  thread_id?: string
  error?: string
  payload?: Record<string, unknown>
}

export interface ContextSource {
  label: string
  memory_type: 'authoritative' | 'episodic' | 'reference' | 'upstream_context'
  context?: string | null
}

export interface MemoryDatasetDetail {
  name: string
  memory_type: 'episodic' | 'reference'
  authoritative_source: string
  retrieval_backend: string
  implemented: boolean
  agents: AgentId[]
  writable: boolean
  seed_mode?: 'demo' | 'runtime'
}

export interface MemoryStatus {
  enabled: boolean
  recall_top_k: number
  memory_context_max_chars: number
  storage_path: string | null
  datasets: Record<string, string>
  dataset_details?: Record<string, MemoryDatasetDetail>
  seeded?: boolean
  seeded_count?: number
  seeded_total?: number
  runtime_seeded_count?: number
  runtime_seeded_total?: number
  fully_populated?: boolean
}

export interface CommOptions {
  template_id?: string
  channel: CommunicationChannel
  language: string
}

export interface CustomerDraft {
  from: string
  to: string
  subject: string
  body: string
  footer: string
  compliance: Array<{ label: string; passed: boolean }>
  approval_status: 'pending' | 'approved' | 'rejected' | 'needs_edits'
}

export interface DispatchResult {
  status: 'sent' | 'queued' | 'failed'
  channel: string
  case_id?: string
  recipient: string
  mode?: string
  path?: string
  provider_id?: string
  sms_gateway_address?: string
  smtp_configured?: boolean
  dispatched_at?: string
  error?: string
}

export interface LogFilters {
  agent_id?: number
  status?: RunStatus
  case_id?: string
  trigger?: TriggerType
  date_from?: string
  date_to?: string
}

export interface DashboardMetrics {
  active_agents: number
  test_runs_today: number
  avg_latency_ms: number
  human_review_queue: number
  failed_runs: number
  pending_approvals: number
}

export type FlowPhase = 'idle' | 'running' | 'completed' | 'failed' | 'interrupted'

export type AgentPhase = 'pending' | 'active' | 'completed' | 'failed' | 'skipped'

export interface ApiCallLog {
  id: string
  agentId: AgentId
  method: string
  url: string
  requestBody?: Record<string, unknown>
  responseBody?: unknown
  status: number
  latencyMs: number
  timestamp: string
  error?: string
}

export interface AgentFlowState {
  agentId: AgentId
  phase: AgentPhase
  currentNodeIndex: number
  result?: AgentRunResult
  threadId?: string
}

export interface ReviewRequest {
  threadId: string
  decision: 'approve' | 'reject' | 'inconclusive' | 'revise'
  feedback?: string
}

export interface SessionRunRecord {
  id: string
  scenarioId: string
  scenarioLabel: string
  startedAt: string
  completedAt?: string
  status: FlowPhase
  apiCalls: ApiCallLog[]
  agents: AgentFlowState[]
  caseId?: string
  workflowThreadId?: string
  workflowEntityId?: string
  hitlAgentId?: 1 | 2 | 5 | 6 | 7 | 8 | 9
}

export interface AdjudicationStatus {
  case_id: string
  review_status: string | null
  outcome: string | null
  approved: boolean
}

export interface ReportMetric {
  metric_id: string
  label: string
  value: string
  change_pct?: number
}

export interface ReportDetail {
  report_id: string
  forecast_run_id: string
  horizon: Horizon
  title: string
  status: string
  produced_at: string
  metrics: ReportMetric[]
  narrative: string
  sources: string[]
  key_movements: Array<{ label: string; direction: 'up' | 'down' | 'flat'; impact: string }>
}

export interface TraceDetailCard {
  title: string
  content: string | Record<string, unknown>
  highlight?: 'high' | 'medium' | 'low' | 'none'
}
