import type { CaseDetail } from '@/types'

export const mockCases: CaseDetail[] = [
  {
    case_id: 'case_001',
    entity_id: 'cust_8821',
    risk_tier: 'Tier3',
    case_status: 'open',
    fraud_score: 0.91,
    anomaly_score: 0.78,
    evidence_status: 'missing',
    customer_name: 'Jordan Miller',
    batch_execution_id: 'batch_2025-06-18',
    sla_due_at: '2025-06-19T14:00:00Z',
    sla_tier: 'Tier3',
    customer_email: 'jordan.miller@example.com',
    transactions: [
      { txn_id: 'txn_100', amount: 120.0, channel: 'mobile', device_id: 'dev_known_01', txn_ts: '2025-06-17T10:00:00Z' },
      { txn_id: 'txn_101', amount: 85.5, channel: 'mobile', device_id: 'dev_known_01', txn_ts: '2025-06-17T14:30:00Z' },
      { txn_id: 'txn_102', amount: 9840.0, channel: 'web', device_id: 'dev_new_99', txn_ts: '2025-06-18T09:15:00Z' },
    ],
    rule_hits: [
      { rule_id: 'R-0142', rule_name: 'velocity_24h', severity: 'high', description: 'More than 5 transactions in 24 hours' },
      { rule_id: 'R-0089', rule_name: 'new_device_high_amount', severity: 'medium', description: 'High-value transaction from unseen device' },
    ],
    anomalies: [
      { alert_id: 'anom_441', feature: 'txn_amount_daily', observed_value: 9840.0, expected_min: 200.0, expected_max: 800.0 },
    ],
    shap: {
      shap_velocity_24h: 0.34,
      shap_new_device: 0.28,
      shap_amount_zscore: 0.19,
      shap_geo_distance_km: 0.12,
      shap_merchant_category_mismatch: null,
    },
  },
  {
    case_id: 'case_002',
    entity_id: 'cust_4410',
    risk_tier: 'Tier2',
    case_status: 'open',
    fraud_score: 0.62,
    anomaly_score: 0.55,
    evidence_status: 'missing',
    customer_name: 'Sam Chen',
    batch_execution_id: 'batch_2025-06-18',
    sla_due_at: '2027-06-19T14:00:00Z',
    sla_tier: 'Tier2',
    customer_email: 'sam.chen@example.com',
    transactions: [
      { txn_id: 'txn_200', amount: 45.0, channel: 'mobile', device_id: 'dev_known_02', txn_ts: '2025-06-17T08:00:00Z' },
      { txn_id: 'txn_201', amount: 320.0, channel: 'web', device_id: 'dev_known_02', txn_ts: '2025-06-18T11:00:00Z' },
    ],
    rule_hits: [
      { rule_id: 'R-0201', rule_name: 'unusual_merchant_category', severity: 'medium', description: 'Merchant category differs from customer profile' },
    ],
    anomalies: [
      { alert_id: 'anom_220', feature: 'txn_amount_daily', observed_value: 320.0, expected_min: 50.0, expected_max: 250.0 },
    ],
    shap: {
      shap_velocity_24h: null,
      shap_new_device: null,
      shap_amount_zscore: 0.15,
      shap_geo_distance_km: 0.08,
      shap_merchant_category_mismatch: 0.22,
    },
  },
]

export const evidenceChips = [
  'Transaction details',
  'Device fingerprint',
  'Login history',
  'Velocity signals',
  'Behavior profile',
  'Beneficiary history',
  'SHAP values',
  'Rule hits',
]

export function getCasePayload(caseId: string): Record<string, unknown> {
  const c = mockCases.find((x) => x.case_id === caseId) ?? mockCases[0]
  return {
    case_id: c.case_id,
    entity_id: c.entity_id,
    risk_tier: c.risk_tier,
    fraud_score: c.fraud_score,
    anomaly_score: c.anomaly_score,
    evidence_status: c.evidence_status,
    transactions: c.transactions,
    rule_hits: c.rule_hits,
    anomalies: c.anomalies,
  }
}
