import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import type { AgentCallParams } from '@/lib/flow/agentEndpoints'
import type { InvestigateResponse } from '@/lib/flow/responseAdapter'
import { delay } from '@/lib/utils'
import type { ApiCallLog } from '@/types'
import { AGENT_ENDPOINTS } from '@/lib/flow/agentEndpoints'
import { inferTemplateFromContext } from '@/data/mockCommunication'

const BASE = '/api'

function uid(): string {
  return Math.random().toString(36).slice(2, 10)
}

export async function mockRunAgent(
  agentId: AgentId,
  params: AgentCallParams,
): Promise<{ response: InvestigateResponse; log: ApiCallLog }> {
  const endpoint = AGENT_ENDPOINTS[agentId]
  const path = endpoint.path(params)
  const body = endpoint.body?.(params)
  const latencyMs = 800 + Math.floor(Math.random() * 1200)
  await delay(latencyMs)

  const threadId = uid()
  const interrupted = agentId === 1 || agentId === 2 || agentId === 5 || agentId === 6 || agentId === 7 || agentId === 8 || agentId === 9

  const output: Record<string, unknown> = {
    agent_id: agentId,
    execution_id: params.executionId,
    feature_set: params.featureSet,
    model_version: params.modelVersion,
    case_id: params.caseId,
    forecast_run_id: params.forecastRunId,
    summary: `Mock output from Agent ${agentId}`,
    nodes_completed: AGENTS[agentId].nodes,
  }

  if (agentId === 1) {
    output.summary = 'Null-rate and duplicate-ID checks failed in curated transactions.'
    output.probable_root_cause = 'Upstream enrichment introduced null payment_amount values and duplicate transaction identifiers.'
    output.recommended_actions = [
      'Quarantine transactions_curated partition for 2025-06-18',
      'Replay enrichment job after source fix',
      'Backfill customer_features coverage for impacted entities',
    ]
  }

  if (agentId === 2) {
    output.candidate_features = ['txn_velocity_24h', 'new_device_ratio']
    output.drifting_features = ['merchant_category_entropy', 'new_device_ratio']
    output.data_quality_flags = ['baseline_std_shift', 'null_coverage_watch']
    output.documentation_md = '# Feature Drift Report\n\nMock feature drift summary for ML review.'
  }

  if (agentId === 6) {
    const templateId = params.commOptions?.template_id ?? inferTemplateFromContext('verification_requested')
    output.template_id = templateId
    output.channel = params.commOptions?.channel ?? 'email'
    output.draft_body = 'Mock customer communication draft'
    output.subject = 'Regarding your account'
  }

  if (agentId === 7) {
    output.coordination_summary = 'Mock coordination summary for analyst review.'
    output.memory_influence_note = 'Prior case_001 SLA breach pattern informed escalation emphasis.'
  }

  if (agentId === 8) {
    output.recommendation = 'revise'
    output.passed_controls = ['precision_min', 'recall_min', 'population_stability']
    output.failed_controls = ['false_positive_ceiling']
    output.evidence_pack = '# Model Validation Report\n\nMock evidence pack for model-risk review.'
  }

  const response: InvestigateResponse = {
    thread_id: threadId,
    interrupted,
    review_status: interrupted
      ? agentId === 1
        ? 'pending_ops_review'
        : agentId === 2
          ? 'pending_ml_review'
          : agentId === 7
        ? 'pending_analyst_review'
        : agentId === 6
          ? 'pending_business_review'
          : agentId === 8
            ? 'pending_model_risk_review'
          : agentId === 9
            ? 'pending_reporting_review'
            : 'pending_reporting_review'
      : null,
    output,
    error: null,
    memory_context:
      agentId === 7
        ? 'Prior approved workflow for case_001 escalated SLA breach with fraud_critical routing.'
        : null,
    memory_influence_summary:
      agentId === 7
        ? 'Memory (advisory): Prior case_001 SLA breach pattern informed escalation emphasis on this run.'
        : null,
    context_sources:
      agentId === 1
        ? [
            {
              label: 'Authoritative data',
              memory_type: 'authoritative',
              context: '{\n  "execution_id": "batch_2025-06-18"\n}',
            },
            {
              label: 'Reference guidance',
              memory_type: 'reference',
              context: 'Batch-control runbooks require hold-until-reviewed handling for failed critical DQ controls.',
            },
          ]
        : agentId === 2
          ? [
              {
                label: 'Authoritative data',
                memory_type: 'authoritative',
                context: '{\n  "feature_set": "payment_risk_v3"\n}',
              },
              {
                label: 'Reference guidance',
                memory_type: 'reference',
                context: 'Feature catalog guidance emphasizes owner, downstream impact, and retraining implications for drifted features.',
              },
            ]
        : agentId === 8
          ? [
              {
                label: 'Authoritative data',
                memory_type: 'authoritative',
                context: '{\n  "model_version": "payment_fraud_v4.2"\n}',
              },
              {
                label: 'Reference guidance',
                memory_type: 'reference',
                context: 'Model standards require threshold-backed recommendations and explicit review gates for failed controls.',
              },
            ]
          : agentId === 9
            ? [
                {
                  label: 'Authoritative data',
                  memory_type: 'authoritative',
                  context: '{\n  "report_id": "forecast_run_daily_003:daily"\n}',
                },
                {
                  label: 'Current upstream explanation',
                  memory_type: 'upstream_context',
                  context: '{\n  "variance_summary": "Volume missed plan because weekend transaction recovery lagged the forecast baseline.",\n  "driver_ids": ["weekend_mix_shift", "bank_holiday_recovery"]\n}',
                },
                {
                  label: 'Reference guidance',
                  memory_type: 'reference',
                  context: 'Reporting guidance requires grounded figures, explicit source lineage, and owner approval before distribution.',
                },
              ]
            : undefined,
  }

  return {
    response,
    log: {
      id: uid(),
      agentId,
      method: endpoint.method,
      url: `${BASE}${path}`,
      requestBody: body,
      responseBody: response,
      status: 200,
      latencyMs,
      timestamp: new Date().toISOString(),
    },
  }
}
