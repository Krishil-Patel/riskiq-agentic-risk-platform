import type { AgentId } from '@/lib/agentRegistry'
import type { Horizon, TriggerType } from '@/types'
import type { JourneyId } from '@/data/journeys'
import { getJourneyForScenario } from '@/data/journeys'
import { mockCases } from '@/data/mockCases'

export type ScenarioCategory =
  | 'batch'
  | 'feature'
  | 'validation'
  | 'case'
  | 'forecast'
  | 'communication'

export interface ScenarioBase {
  id: string
  category: ScenarioCategory
  label: string
  description: string
  goal: string
  story: string
  successCriteria: string
  expectedFlow: string
  agents: AgentId[]
  executionStages?: AgentId[][]
  isHero?: boolean
  variantOf?: string
}

export interface BatchScenario extends ScenarioBase {
  category: 'batch'
  executionId: string
  trigger: TriggerType
}

export interface FeatureScenario extends ScenarioBase {
  category: 'feature'
  featureSet: string
  publicationId: string
  trigger: TriggerType
}

export interface ValidationScenario extends ScenarioBase {
  category: 'validation'
  modelVersion: string
  experimentId: string
  trigger: TriggerType
}

export interface CaseScenario extends ScenarioBase {
  category: 'case'
  caseId: string
  riskTier: string
  trigger: TriggerType
  executionStages: AgentId[][]
}

export interface ForecastScenario extends ScenarioBase {
  category: 'forecast'
  forecastRunId: string
  horizon: Horizon
  expectedOutcome: string
}

export interface CommunicationScenario extends ScenarioBase {
  category: 'communication'
  caseId: string
  templateId: string
  prerequisite?: string
}

export type Scenario =
  | BatchScenario
  | FeatureScenario
  | ValidationScenario
  | CaseScenario
  | ForecastScenario
  | CommunicationScenario

const CASE_FLOW = 'Fraud and anomaly analysis run in parallel, then workflow coordination and human adjudication.'
const CASE_STAGES: AgentId[][] = [[3, 4], [7]]
const OPS_FLOW = 'Run the current operations agent, stop at human review, approve, then continue to the next MLOps checkpoint.'

export const batchScenarios: BatchScenario[] = [
  {
    id: 'batch_failure_triage',
    category: 'batch',
    label: 'Batch failure: July 3 payment risk pipeline',
    description: 'batch_2026-07-03 failed after upstream enrichment drift broke curated controls.',
    goal: 'Draft a grounded incident summary and recommended actions for ops review.',
    story:
      'The July 3, 2026 daily payment risk pipeline failed after a late enrichment schema change pushed null-rate, duplicate-ID, and key-coverage checks past threshold across transactions_curated and customer_features.',
    successCriteria: 'Incident draft surfaces affected datasets, failed rules, root cause hypothesis, and remediation actions.',
    expectedFlow: OPS_FLOW,
    agents: [1],
    executionId: 'batch_2026-07-03',
    trigger: 'dq_batch_failure',
    isHero: true,
  },
]

export const featureScenarios: FeatureScenario[] = [
  {
    id: 'feature_publication_review',
    category: 'feature',
    label: 'Feature publication: payment_risk_v4',
    description: 'payment_risk_v4 published after the July 3 rerun with current vs baseline comparison.',
    goal: 'Review feature drift and documentation before the feature set is used downstream.',
    story:
      'After the repaired July 3 rerun, payment_risk_v4 was published with materially shifted velocity and device features versus baseline. ML review needs to decide whether to approve, monitor, or hold downstream use.',
    successCriteria: 'Drifting features, data-quality flags, and candidate actions are summarized for ML review.',
    expectedFlow: OPS_FLOW,
    agents: [2],
    featureSet: 'payment_risk_v4',
    publicationId: 'pub_2026_07_03',
    trigger: 'feature_store_published',
    isHero: true,
  },
]

export const validationScenarios: ValidationScenario[] = [
  {
    id: 'candidate_model_validation',
    category: 'validation',
    label: 'Candidate model: payment_fraud_v4.3',
    description: 'payment_fraud_v4.3 evaluated against approved thresholds and the July 3 feature evidence.',
    goal: 'Assemble a promotion recommendation with failed controls and supporting evidence.',
    story:
      'The payment_fraud_v4.3 candidate completed evaluation under experiment exp_payment_fraud_v4_3 using payment_risk_v4. Model risk needs a concise evidence pack that reflects the upstream batch incident and feature review before promotion.',
    successCriteria: 'Recommendation, passed controls, failed controls, and evidence pack are ready for model-risk review.',
    expectedFlow: OPS_FLOW,
    agents: [8],
    modelVersion: 'payment_fraud_v4.3',
    experimentId: 'exp_payment_fraud_v4_3',
    trigger: 'candidate_model_evaluated',
    isHero: true,
  },
]

export const caseScenarios: CaseScenario[] = [
  {
    id: 'tier3_velocity_spike',
    category: 'case',
    label: 'High-risk fraud: new device + $9.8k payment',
    description: 'Jordan Miller — $9,840 web transaction from a new device with velocity rule hits.',
    goal: 'Decide whether to escalate a Tier 3 fraud case before SLA breach.',
    story:
      'Jordan Miller made a $9,840 web payment from an unseen device after several smaller mobile transactions. Fraud score 0.91, anomaly 0.78.',
    successCriteria: 'Fraud + anomaly narratives drafted, workflow routes to human adjudication.',
    expectedFlow: CASE_FLOW,
    agents: [3, 4, 7],
    executionStages: CASE_STAGES,
    caseId: 'case_001',
    riskTier: 'Tier3',
    trigger: 'fraud_anomaly_combined',
    isHero: true,
  },
  {
    id: 'tier3_rule_escalation',
    category: 'case',
    label: 'Variant: rule-hit emphasis (same case)',
    description: 'Same case_001 data with fraud-risk trigger — emphasizes velocity and new-device rules.',
    goal: 'Same as hero — test rule-hit framing in fraud narrative.',
    story: 'Same Jordan Miller case — variant trigger stresses rule escalation path over combined alert.',
    successCriteria: 'Rule hits and SHAP contributors surface prominently in fraud draft.',
    expectedFlow: CASE_FLOW,
    agents: [3, 4, 7],
    executionStages: CASE_STAGES,
    caseId: 'case_001',
    riskTier: 'Tier3',
    trigger: 'fraud_risk_case_created',
    variantOf: 'tier3_velocity_spike',
  },
  {
    id: 'tier2_merchant_drift',
    category: 'case',
    label: 'Moderate risk: unusual merchant category',
    description: 'Sam Chen — merchant category mismatch with moderate fraud/anomaly scores.',
    goal: 'Review a Tier 2 anomaly-led case with lighter escalation path.',
    story:
      'Sam Chen spent $320 at an unusual merchant category. Fraud 0.62, anomaly 0.55 — peer baseline exceeded but no device change.',
    successCriteria: 'Anomaly narrative leads; workflow completes with adjudication gate.',
    expectedFlow: CASE_FLOW,
    agents: [3, 4, 7],
    executionStages: CASE_STAGES,
    caseId: 'case_002',
    riskTier: 'Tier2',
    trigger: 'anomaly_alert_created',
    isHero: true,
  },
  {
    id: 'tier2_peer_deviation',
    category: 'case',
    label: 'Variant: peer baseline deviation (same case)',
    description: 'Same case_002 — combined trigger emphasizing peer p95 deviation.',
    goal: 'Same as hero — test peer-comparison framing.',
    story: 'Same Sam Chen case — variant stresses daily amount vs peer baseline upper bound.',
    successCriteria: 'Peer deviation appears in anomaly explanation.',
    expectedFlow: CASE_FLOW,
    agents: [3, 4, 7],
    executionStages: CASE_STAGES,
    caseId: 'case_002',
    riskTier: 'Tier2',
    trigger: 'fraud_anomaly_combined',
    variantOf: 'tier2_merchant_drift',
  },
]

export const forecastScenarios: ForecastScenario[] = [
  {
    id: 'forecast_on_track',
    category: 'forecast',
    label: 'Variant: on-track daily forecast',
    description: 'forecast_run_daily_001 — within ~2% variance, minor seasonality.',
    goal: 'Explain a low-variance forecast with no drift.',
    story: 'Daily volume tracks forecast closely — small seasonality offset only.',
    successCriteria: 'Low variance narrative, no drift flag.',
    expectedFlow: 'Load forecast and actuals, explain minor seasonality offset.',
    agents: [5],
    forecastRunId: 'forecast_run_daily_001',
    horizon: 'daily',
    expectedOutcome: 'Low variance, no drift detected',
    variantOf: 'forecast_large_miss',
  },
  {
    id: 'forecast_large_miss',
    category: 'forecast',
    label: 'Forecast miss: 13.9% daily overshoot',
    description: 'July 3 web volume surge drives the largest daily variance and continues to reporting.',
    goal: 'Explain why actuals exceeded forecast and identify top drivers.',
    story:
      'After the repaired July 3 rerun, daily transaction volume overshot forecast by 13.9% as deferred web payments and holiday-week velocity spiked above expectation.',
    successCriteria: 'Variance explained with driver attribution; ready for a Reporting draft.',
    expectedFlow: 'Load forecast and actuals, explain variance from driver attribution.',
    agents: [5],
    forecastRunId: 'forecast_run_daily_003',
    horizon: 'daily',
    expectedOutcome: 'Drift detected, deferred_web_volume top driver',
    isHero: true,
  },
  {
    id: 'forecast_monthly_dip',
    category: 'forecast',
    label: 'Variant: monthly seasonal dip',
    description: 'forecast_run_monthly_001 — June undershoot, summer seasonality.',
    goal: 'Explain monthly variance with seasonality as lead driver.',
    story: 'Monthly revenue tracked below forecast — mid-week seasonality is the primary negative driver.',
    successCriteria: 'Seasonality dominates attribution table.',
    expectedFlow: 'Explain monthly variance; pairs with monthly report.',
    agents: [5],
    forecastRunId: 'forecast_run_monthly_001',
    horizon: 'monthly',
    expectedOutcome: 'Seasonality driver dominates attribution',
    variantOf: 'forecast_large_miss',
  },
]

export const communicationScenarios: CommunicationScenario[] = [
  {
    id: 'post_adjudication_draft',
    category: 'communication',
    label: 'Payment delay notice after adjudication',
    description: 'Draft customer email for Jordan Miller (case_001) after workflow approval.',
    goal: 'Produce a guardrail-checked customer notice for business approval.',
    story:
      'After adjudication on case_001, draft a payment-delay notice using the approved template — no dispatch until business signs off.',
    successCriteria: 'Draft passes guardrails and stops at business_approval HITL.',
    expectedFlow: 'Select template, fill draft, guardrail check, business approval interrupt.',
    agents: [6],
    caseId: 'case_001',
    templateId: 'payment_delay_notice',
    prerequisite: 'Approve Workflow Coordination adjudication on case_001 first.',
    isHero: true,
  },
  {
    id: 'post_adjudication_draft_case_002',
    category: 'communication',
    label: 'Account activity alert after adjudication',
    description: 'Draft customer email for Sam Chen (case_002) after workflow approval.',
    goal: 'Produce a guardrail-checked customer notice for business approval.',
    story:
      'After adjudication on case_002, draft an account-activity alert using the approved template — no dispatch until business signs off.',
    successCriteria: 'Draft passes guardrails and stops at business_approval HITL.',
    expectedFlow: 'Select template, fill draft, guardrail check, business approval interrupt.',
    agents: [6],
    caseId: 'case_002',
    templateId: 'account_activity_alert',
    prerequisite: 'Approve Workflow Coordination adjudication on case_002 first.',
    isHero: true,
  },
]

export function getPostAdjudicationScenarioId(caseId: string): string {
  if (caseId === 'case_002') return 'post_adjudication_draft_case_002'
  return 'post_adjudication_draft'
}

export function resolveCommunicationScenarioId(
  requestedScenarioId: string | undefined,
  adjudicatedCaseId: string | null,
): string {
  if (adjudicatedCaseId) {
    return getPostAdjudicationScenarioId(adjudicatedCaseId)
  }
  return requestedScenarioId ?? 'post_adjudication_draft'
}

export function buildCommunicationScenarioForCase(caseId: string): CommunicationScenario | undefined {
  const caseData = mockCases.find((c) => c.case_id === caseId)
  if (!caseData) return undefined

  const templateId = caseId === 'case_002' ? 'account_activity_alert' : 'payment_delay_notice'
  const id = getPostAdjudicationScenarioId(caseId)

  return {
    id,
    category: 'communication',
    label:
      caseId === 'case_002'
        ? 'Account activity alert after adjudication'
        : 'Payment delay notice after adjudication',
    description: `Draft customer email for ${caseData.customer_name} (${caseId}) after workflow approval.`,
    goal: 'Produce a guardrail-checked customer notice for business approval.',
    story: `After adjudication on ${caseId}, draft a customer notice using the approved template — no dispatch until business signs off.`,
    successCriteria: 'Draft passes guardrails and stops at business_approval HITL.',
    expectedFlow: 'Select template, fill draft, guardrail check, business approval interrupt.',
    agents: [6],
    caseId,
    templateId,
    prerequisite: `Approve Workflow Coordination adjudication on ${caseId} first.`,
    isHero: caseId === 'case_001',
  }
}

export const allScenarios: Scenario[] = [
  ...batchScenarios,
  ...featureScenarios,
  ...validationScenarios,
  ...caseScenarios,
  ...forecastScenarios,
  ...communicationScenarios,
]

export function getScenario(id: string): Scenario | undefined {
  const found = allScenarios.find((s) => s.id === id)
  if (found) return found

  if (id.startsWith('post_adjudication_draft_')) {
    const caseId = id.replace('post_adjudication_draft_', '')
    if (caseId.startsWith('case_')) {
      return buildCommunicationScenarioForCase(caseId)
    }
  }

  return undefined
}

export function scenariosByCategory(category: ScenarioCategory): Scenario[] {
  return allScenarios.filter((s) => s.category === category)
}

export function getHeroScenarios(category: ScenarioCategory): Scenario[] {
  return scenariosByCategory(category).filter((s) => s.isHero)
}

export function getVariantScenarios(parentId: string): Scenario[] {
  return allScenarios.filter((s) => s.variantOf === parentId)
}

export function getHeroAndVariantsForCategory(category: ScenarioCategory): {
  heroes: Scenario[]
  variantsByHero: Record<string, Scenario[]>
} {
  const heroes = getHeroScenarios(category)
  const variantsByHero: Record<string, Scenario[]> = {}
  for (const hero of heroes) {
    variantsByHero[hero.id] = getVariantScenarios(hero.id)
  }
  return { heroes, variantsByHero }
}

export { getJourneyForScenario }
export type { JourneyId }

export function getExecutionStages(scenario: Scenario): AgentId[][] {
  if ('executionStages' in scenario && scenario.executionStages) {
    return scenario.executionStages
  }
  return [scenario.agents]
}
