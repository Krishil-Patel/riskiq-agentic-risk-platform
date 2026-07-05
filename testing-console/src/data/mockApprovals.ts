import type { ApprovalItem } from '@/types'

export const mockApprovals: ApprovalItem[] = [
  {
    id: 'apr_001',
    case_id: 'case_001',
    agent_id: 7,
    approval_type: 'analyst_adjudication',
    risk_level: 'high',
    status: 'pending',
    created_at: '2025-06-18T10:12:00Z',
    summary: 'Workflow coordination complete — analyst adjudication required',
    agent_output: { human_review_required: true, review_status: 'pending_analyst_review' },
    evidence: { fraud_score: 0.91, anomaly_score: 0.78 },
    audit_trail: [
      { timestamp: '2025-06-18T10:10:00Z', action: 'workflow_coordinated', actor: 'agent_7' },
      { timestamp: '2025-06-18T10:12:00Z', action: 'hitl_interrupt', actor: 'system' },
    ],
  },
  {
    id: 'apr_002',
    case_id: 'case_001',
    agent_id: 6,
    approval_type: 'customer_communication',
    risk_level: 'medium',
    status: 'pending',
    created_at: '2025-06-18T07:15:00Z',
    summary: 'Payment delay notice draft awaiting business approval',
    agent_output: {
      subject: 'Regarding recent account activity',
      channel: 'email',
      template_id: 'payment_delay_notice',
    },
    audit_trail: [
      { timestamp: '2025-06-18T07:14:00Z', action: 'draft_created', actor: 'agent_6' },
      { timestamp: '2025-06-18T07:15:00Z', action: 'guardrail_passed', actor: 'system' },
    ],
  },
  {
    id: 'apr_003',
    case_id: 'forecast_run_daily_003',
    agent_id: 9,
    approval_type: 'reporting_review',
    risk_level: 'medium',
    status: 'pending',
    created_at: '2026-07-03T08:00:00Z',
    summary: 'Daily transaction volume report narrative pending reporting review for the July 3 recovery window',
    agent_output: {
      report_id: 'forecast_run_daily_003:daily',
      narrative_status: 'draft_ready',
    },
    audit_trail: [
      { timestamp: '2026-07-03T08:00:00Z', action: 'report_drafted', actor: 'agent_9' },
    ],
  },
  {
    id: 'apr_004',
    case_id: 'case_002',
    agent_id: 7,
    approval_type: 'escalation_approval',
    risk_level: 'low',
    status: 'needs_edits',
    created_at: '2025-06-18T09:45:00Z',
    summary: 'Escalation review — missing device fingerprint evidence',
    agent_output: {
      escalation: { reason: 'missing_evidence', severity: 'medium' },
      routing_decision: { assigned_queue: 'tier2_analyst', effective_tier: 'Tier2' },
    },
    audit_trail: [
      { timestamp: '2025-06-18T09:44:00Z', action: 'escalation_proposed', actor: 'agent_7' },
    ],
  },
]
