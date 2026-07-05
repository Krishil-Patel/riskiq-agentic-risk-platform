import { AGENTS } from '@/lib/agentRegistry'
import { delay } from '@/lib/utils'
import { mockApprovals } from '@/data/mockApprovals'
import { evidenceChips, getCasePayload, mockCases } from '@/data/mockCases'
import { mockForecasts } from '@/data/mockForecasts'
import { mockLogs } from '@/data/mockLogs'
import { mockActivity, mockRuns } from '@/data/mockRuns'
import type { AgentRunResult, CaseSummary, ForecastRunSummary, PipelineNodeResult, RunStatus, TriggerType } from '@/types'
import type { ApprovalDecision, CommOptions, Horizon, LogFilters } from '@/types'
import type { TestingConsoleApi } from './types'

let approvals = [...mockApprovals]

function uid(): string {
  return Math.random().toString(36).slice(2, 10)
}

async function simulateNodes(agentId: 3 | 4 | 5 | 6 | 7): Promise<PipelineNodeResult[]> {
  const agent = AGENTS[agentId]
  const nodes: PipelineNodeResult[] = []
  for (const node of agent.nodes) {
    await delay(400 + Math.random() * 400)
    nodes.push({
      node,
      status: 'completed',
      latency_ms: Math.floor(40 + Math.random() * 600),
      tools: node === 'assemble_evidence' ? agent.tools : agent.conceptualTools,
      output_preview: `Completed ${node}`,
    })
  }
  return nodes
}

function agentsForTrigger(trigger: TriggerType): (3 | 4 | 5 | 6 | 7)[] {
  switch (trigger) {
    case 'fraud_risk_case_created':
      return [3, 7]
    case 'anomaly_alert_created':
      return [4, 7]
    case 'fraud_anomaly_combined':
      return [3, 4, 7]
    case 'forecast_produced':
      return [5]
    case 'case_adjudicated':
    case 'customer_contact_required':
      return [6]
    default:
      return [7]
  }
}

export const mockApi: TestingConsoleApi = {
  async getHealth() {
    await delay(100)
    return { status: 'ok', db: 'mock', llm_kill_switch: false }
  },

  async getDashboardMetrics() {
    await delay(150)
    const uniqueRunIds = new Set(mockRuns.map((run) => run.run_id))
    return {
      active_agents: 9,
      test_runs_today: uniqueRunIds.size,
      avg_latency_ms: Math.round(mockRuns.reduce((s, r) => s + r.latency_ms, 0) / mockRuns.length),
      human_review_queue: mockApprovals.filter((a) => a.status === 'pending').length,
      failed_runs: mockRuns.filter((r) => r.status === 'failed').length,
      pending_approvals: mockApprovals.filter((a) => a.status === 'pending').length,
    }
  },

  async listCases() {
    await delay(100)
    return mockCases.map(
      (c): CaseSummary => ({
        case_id: c.case_id,
        entity_id: c.entity_id,
        risk_tier: c.risk_tier,
        case_status: c.case_status,
        fraud_score: c.fraud_score,
        anomaly_score: c.anomaly_score,
        evidence_status: c.evidence_status,
        customer_name: c.customer_name,
      }),
    )
  },

  async getCase(caseId: string) {
    await delay(100)
    const c = mockCases.find((x) => x.case_id === caseId)
    if (!c) throw new Error(`Case ${caseId} not found`)
    return c
  },

  async listForecastRuns() {
    await delay(100)
    return mockForecasts.map(
      (f): ForecastRunSummary => ({
        forecast_run_id: f.forecast_run_id,
        horizon: f.horizon,
        metric: f.metric,
        unit: f.unit,
        status: f.status,
        produced_at: f.produced_at,
      }),
    )
  },

  async getForecastRun(runId: string) {
    await delay(100)
    const f = mockForecasts.find((x) => x.forecast_run_id === runId)
    if (!f) throw new Error(`Forecast run ${runId} not found`)
    return f
  },

  async listRuns() {
    await delay(100)
    return mockRuns
  },

  async listApprovals() {
    await delay(100)
    return approvals
  },

  async listLogs(filters?: LogFilters) {
    await delay(100)
    let logs = [...mockLogs]
    if (filters?.agent_id) logs = logs.filter((l) => l.agent_id === filters.agent_id)
    if (filters?.status) logs = logs.filter((l) => l.status === filters.status)
    if (filters?.case_id) logs = logs.filter((l) => l.case_id === filters.case_id)
    if (filters?.trigger) logs = logs.filter((l) => l.trigger === filters.trigger)
    return logs.sort((a, b) => b.timestamp.localeCompare(a.timestamp))
  },

  async runInvestigation(caseId: string, trigger: TriggerType) {
    const agentIds = agentsForTrigger(trigger)
    const agents: AgentRunResult[] = []
    const started = Date.now()
    for (const id of agentIds) {
      const nodes = await simulateNodes(id)
      const output = { agent_id: id, case_id: caseId, summary: `Mock Agent ${id} output` }
      agents.push({ agent_id: id, status: 'completed', nodes, output })
    }
    const interrupted = agentIds.includes(7)
    return {
      run_id: `run_${uid()}`,
      thread_id: uid(),
      trigger,
      status: (interrupted ? 'interrupted' : 'completed') as RunStatus,
      latency_ms: Date.now() - started,
      started_at: new Date().toISOString(),
      agents,
      state: { case_id: caseId, agent_outputs: Object.fromEntries(agents.map((a) => [a.agent_id, a.output])) },
      output: Object.fromEntries(agents.map((a) => [a.agent_id, a.output])),
      interrupted,
      review_status: interrupted ? 'pending_analyst_review' : undefined,
      approval_required: interrupted,
    }
  },

  async runForecastExplanation(runId: string, _horizon: Horizon) {
    const f = mockForecasts.find((x) => x.forecast_run_id === runId) ?? mockForecasts[1]
    const started = Date.now()
    const nodes = await simulateNodes(5)
    return {
      run_id: `run_${uid()}`,
      thread_id: uid(),
      trigger: 'forecast_produced' as TriggerType,
      status: 'completed' as RunStatus,
      latency_ms: Date.now() - started,
      started_at: new Date().toISOString(),
      agents: [{ agent_id: 5, status: 'completed', nodes, output: { narrative: f.narrative, variance_pct: f.variance_pct } }],
      output: { forecast_run_id: runId, narrative: f.narrative, drivers: f.drivers, variance_pct: f.variance_pct },
    }
  },

  async runCustomerComm(caseId: string, opts: CommOptions) {
    const started = Date.now()
    const nodes = await simulateNodes(6)
    return {
      run_id: `run_${uid()}`,
      thread_id: uid(),
      trigger: 'case_adjudicated' as TriggerType,
      status: 'interrupted' as RunStatus,
      latency_ms: Date.now() - started,
      started_at: new Date().toISOString(),
      agents: [{ agent_id: 6, status: 'completed', nodes }],
      interrupted: true,
      review_status: 'pending_business_review',
      approval_required: true,
      output: { case_id: caseId, template_id: opts.template_id, channel: opts.channel },
    }
  },

  async submitApproval(id: string, decision: ApprovalDecision) {
    await delay(300)
    approvals = approvals.map((a) =>
      a.id === id
        ? {
            ...a,
            status: decision === 'approve' ? 'approved' : decision === 'reject' ? 'rejected' : 'needs_edits',
          }
        : a,
    )
  },

  async getCustomerDraft(_caseId: string) {
    await delay(100)
    return {
      from: 'fraud-team@retailrisk.example.com',
      to: 'jordan.miller@example.com',
      subject: 'Regarding recent account activity',
      body: 'Dear Jordan,\n\nWe are reviewing recent activity on your account related to a transaction on June 18. No action is required from you at this time.\n\nIf you did not authorize this activity, please contact us within 48 hours.\n\nThank you,\nRetail Risk Team',
      footer: 'This message was drafted by an automated system and requires human approval before sending.',
      compliance: [
        { label: 'Approved template only', passed: true },
        { label: 'No internal rules revealed', passed: true },
        { label: 'No thresholds revealed', passed: true },
        { label: 'No model internals', passed: true },
        { label: 'No unverified conclusion', passed: true },
        { label: 'No unnecessary PII', passed: true },
        { label: 'Human approval required before sending', passed: true },
      ],
      approval_status: 'pending' as const,
    }
  },
}

export { mockActivity, getCasePayload, evidenceChips }
