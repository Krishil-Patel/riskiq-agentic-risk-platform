import type { TraceDetailCard } from '@/types'
import { mockCases } from '@/data/mockCases'

function shapDrivers(shap: Record<string, number | null>): string[] {
  return Object.entries(shap)
    .filter(([, v]) => v != null && v > 0)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))
    .slice(0, 3)
    .map(([k, v]) => `${k.replace('shap_', '')} (+${v?.toFixed(2)})`)
}

function buildFromCase(caseId: string): TraceDetailCard[] {
  const c = mockCases.find((x) => x.case_id === caseId)
  if (!c) return []

  const highRisk = c.fraud_score >= 0.8 || c.anomaly_score >= 0.7
  const missingItems =
    c.evidence_status === 'missing'
      ? ['device_fingerprint', 'ip_geolocation_history', 'merchant_category_verification']
      : []

  return [
    {
      title: 'Fraud / Trust Summary',
      content: {
        risk_score: Math.max(c.fraud_score, c.anomaly_score),
        risk_level: highRisk ? 'High' : c.risk_tier,
        top_drivers: shapDrivers(c.shap),
        fraud_score: c.fraud_score,
      },
      highlight: highRisk ? 'high' : 'none',
    },
    {
      title: 'Anomaly Evaluation',
      content: {
        anomaly_score: c.anomaly_score,
        detection_status: c.anomaly_score >= 0.5 ? 'Confirmed' : 'Under review',
        primary_feature: c.anomalies[0]?.feature ?? '—',
        observed_value: c.anomalies[0]?.observed_value,
        expected_range: c.anomalies[0]
          ? `${c.anomalies[0].expected_min} – ${c.anomalies[0].expected_max}`
          : '—',
      },
    },
    {
      title: 'Routing Decision',
      content: {
        route: highRisk ? 'Human Review' : 'Tier2 analyst queue',
        assigned_queue: c.risk_tier === 'Tier3' ? 'tier3_analyst' : 'tier2_analyst',
        effective_tier: c.risk_tier,
        reason: highRisk
          ? 'Combined fraud and anomaly scores exceed escalation threshold'
          : 'Moderate risk — standard review path',
      },
    },
    {
      title: 'Missing Evidence',
      content: {
        items: missingItems,
        evidence_status: c.evidence_status,
      },
      highlight: missingItems.length > 0 ? 'medium' : 'none',
    },
    {
      title: 'Escalation',
      content: {
        escalated: highRisk,
        sla_tier: c.sla_tier,
        sla_due_at: c.sla_due_at,
        escalation_reason: highRisk ? 'High-value transaction with velocity and device signals' : 'None',
      },
    },
    {
      title: 'Human Review Required',
      content: highRisk
        ? 'Yes — High risk case requires analyst adjudication before customer contact.'
        : 'No — case within auto-routing thresholds.',
      highlight: highRisk ? 'high' : 'none',
    },
  ]
}

export function getTraceDetailsForCase(
  caseId: string | null | undefined,
  output?: Record<string, unknown>,
  hasRun?: boolean,
): TraceDetailCard[] | null {
  if (hasRun && output) return traceDetailsFromOutput(output, caseId)
  if (!caseId) return null
  return buildFromCase(caseId)
}

export function traceDetailsFromOutput(
  output: Record<string, unknown>,
  caseId?: string | null,
): TraceDetailCard[] {
  const fallback = caseId ? buildFromCase(caseId) : []
  const fb = (title: string) => fallback.find((c) => c.title === title)

  const humanReview =
    output.human_review_required === true ||
    output.routing_decision === 'Human Review' ||
    (fb('Human Review Required')?.content as string)?.startsWith('Yes')

  return [
    {
      title: 'Fraud / Trust Summary',
      content: {
        risk_score: output.fraud_score ?? output.risk_score ?? (fb('Fraud / Trust Summary')?.content as Record<string, unknown>)?.risk_score,
        risk_level: (output.risk_level as string) ?? (humanReview ? 'High' : 'Medium'),
        top_drivers: output.top_drivers ?? (fb('Fraud / Trust Summary')?.content as Record<string, unknown>)?.top_drivers,
        fraud_score: output.fraud_score,
      },
      highlight: humanReview ? 'high' : 'none',
    },
    {
      title: 'Anomaly Evaluation',
      content: {
        anomaly_score: output.anomaly_score ?? (fb('Anomaly Evaluation')?.content as Record<string, unknown>)?.anomaly_score,
        detection_status: output.anomaly_status ?? 'Confirmed',
        primary_feature: output.primary_feature ?? (fb('Anomaly Evaluation')?.content as Record<string, unknown>)?.primary_feature,
        observed_value: output.observed_value,
        expected_range: output.expected_range,
      },
    },
    {
      title: 'Routing Decision',
      content: {
        route: output.routing_decision ?? (humanReview ? 'Human Review' : 'Auto-close'),
        assigned_queue: output.assigned_queue ?? 'tier3_analyst',
        effective_tier: output.effective_tier ?? output.risk_tier,
        reason: output.routing_reason ?? 'Workflow coordinator decision based on upstream agents',
      },
    },
    {
      title: 'Missing Evidence',
      content: {
        items: output.missing_evidence ?? (fb('Missing Evidence')?.content as Record<string, unknown>)?.items ?? [],
        evidence_status: output.evidence_status ?? 'incomplete',
      },
      highlight: 'medium',
    },
    {
      title: 'Escalation',
      content: {
        escalated: output.escalation ?? humanReview,
        sla_tier: output.sla_tier ?? 'Tier3',
        sla_due_at: output.sla_due_at,
        escalation_reason: output.escalation_reason,
      },
    },
    {
      title: 'Human Review Required',
      content: humanReview
        ? 'Yes — High risk case requires analyst adjudication before customer contact.'
        : 'No',
      highlight: humanReview ? 'high' : 'none',
    },
  ]
}

/** @deprecated use getTraceDetailsForCase */
export const mockTraceDetails = buildFromCase('case_001')
