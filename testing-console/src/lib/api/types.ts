import type {
  ApprovalDecision,
  ApprovalItem,
  AuditLogEntry,
  CaseDetail,
  CaseSummary,
  CommOptions,
  CustomerDraft,
  DashboardMetrics,
  ForecastDetail,
  ForecastRunSummary,
  HealthResponse,
  Horizon,
  LogFilters,
  RunResult,
  TestRunRecord,
  TriggerType,
} from '@/types'

export interface TestingConsoleApi {
  getHealth(): Promise<HealthResponse>
  getDashboardMetrics(): Promise<DashboardMetrics>
  listCases(): Promise<CaseSummary[]>
  getCase(caseId: string): Promise<CaseDetail>
  listForecastRuns(): Promise<ForecastRunSummary[]>
  getForecastRun(runId: string): Promise<ForecastDetail>
  listRuns(): Promise<TestRunRecord[]>
  listApprovals(): Promise<ApprovalItem[]>
  listLogs(filters?: LogFilters): Promise<AuditLogEntry[]>
  runInvestigation(caseId: string, trigger: TriggerType, payload?: Record<string, unknown>): Promise<RunResult>
  runForecastExplanation(runId: string, horizon: Horizon): Promise<RunResult>
  runCustomerComm(caseId: string, opts: CommOptions): Promise<RunResult>
  submitApproval(id: string, decision: ApprovalDecision, comment?: string): Promise<void>
  getCustomerDraft(caseId: string): Promise<CustomerDraft>
}
