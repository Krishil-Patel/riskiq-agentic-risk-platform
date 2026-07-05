export type JourneyId =
  | 'operations_mlops'
  | 'fraud_case_lifecycle'
  | 'forecast_reporting'

export type JourneyStepStatus = 'pending' | 'active' | 'complete' | 'blocked'

export interface JourneyStep {
  id: string
  label: string
  labPath: string
  scenarioId?: string
  reportId?: string
}

export interface Journey {
  id: JourneyId
  label: string
  goal: string
  heroScenarioId: string
  steps: JourneyStep[]
}

export const JOURNEYS: Record<JourneyId, Journey> = {
  operations_mlops: {
    id: 'operations_mlops',
    label: 'Batch/Model Readiness',
    goal: 'Triage a failed batch, review feature drift, then validate the candidate model before promotion.',
    heroScenarioId: 'batch_failure_triage',
    steps: [
      {
        id: 'batch',
        label: 'Batch control',
        labPath: '/labs/operations/batch',
        scenarioId: 'batch_failure_triage',
      },
      {
        id: 'features',
        label: 'Feature analysis',
        labPath: '/labs/operations/features',
        scenarioId: 'feature_publication_review',
      },
      {
        id: 'validation',
        label: 'Model validation',
        labPath: '/labs/operations/validation',
        scenarioId: 'candidate_model_validation',
      },
    ],
  },
  fraud_case_lifecycle: {
    id: 'fraud_case_lifecycle',
    label: 'Fraud Detection',
    goal: 'Investigate a suspicious payment, get human adjudication, then draft customer communication.',
    heroScenarioId: 'tier3_velocity_spike',
    steps: [
      {
        id: 'investigate',
        label: 'Investigate & adjudicate',
        labPath: '/labs/case-investigation',
        scenarioId: 'tier3_velocity_spike',
      },
      {
        id: 'communicate',
        label: 'Customer comm',
        labPath: '/labs/communication',
        scenarioId: 'post_adjudication_draft',
      },
    ],
  },
  forecast_reporting: {
    id: 'forecast_reporting',
    label: 'Forecast & reporting',
    goal: 'Explain a forecast miss, then generate a grounded executive report for approval.',
    heroScenarioId: 'forecast_large_miss',
    steps: [
      {
        id: 'explain',
        label: 'Explain variance',
        labPath: '/labs/forecast',
        scenarioId: 'forecast_large_miss',
      },
      {
        id: 'report',
        label: 'Generate report',
        labPath: '/labs/reporting',
        reportId: 'forecast_run_daily_003:daily',
      },
    ],
  },
}

export function getJourney(id: JourneyId): Journey {
  return JOURNEYS[id]
}

export function getJourneyForScenario(scenarioId: string): Journey | undefined {
  if (
    scenarioId === 'batch_failure_triage' ||
    scenarioId === 'feature_publication_review' ||
    scenarioId === 'candidate_model_validation'
  ) {
    return JOURNEYS.operations_mlops
  }
  if (
    scenarioId === 'tier3_velocity_spike' ||
    scenarioId === 'tier3_rule_escalation' ||
    scenarioId === 'tier2_merchant_drift' ||
    scenarioId === 'tier2_peer_deviation' ||
    scenarioId === 'post_adjudication_draft' ||
    scenarioId === 'post_adjudication_draft_case_002'
  ) {
    return JOURNEYS.fraud_case_lifecycle
  }
  if (
    scenarioId === 'forecast_large_miss' ||
    scenarioId === 'forecast_on_track' ||
    scenarioId === 'forecast_monthly_dip'
  ) {
    return JOURNEYS.forecast_reporting
  }
  return undefined
}

export function getReportIdForForecastScenario(scenarioId: string): string | undefined {
  const map: Record<string, string> = {
    forecast_large_miss: 'forecast_run_daily_003:daily',
    forecast_monthly_dip: 'forecast_run_monthly_001:monthly',
  }
  return map[scenarioId]
}
