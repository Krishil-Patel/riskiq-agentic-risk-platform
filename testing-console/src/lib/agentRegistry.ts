export type AgentId = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9

export type AgentAccent =
  | 'batch'
  | 'feature'
  | 'fraud'
  | 'anomaly'
  | 'forecast'
  | 'comm'
  | 'workflow'
  | 'validation'
  | 'reporting'

export interface AgentDefinition {
  id: AgentId
  label: string
  shortName: string
  backendContext: string
  accent: AgentAccent
  labPath: string
  nodes: string[]
  tools?: string[]
  conceptualTools?: string[]
  disclaimer?: string
}

export const AGENTS: Record<AgentId, AgentDefinition> = {
  1: {
    id: 1,
    label: 'Batch Control',
    shortName: 'Batch Control',
    backendContext: 'batch_control',
    accent: 'batch',
    labPath: '/labs/operations/batch',
    nodes: ['intake_failure', 'analyze_dq', 'draft_incident', 'validate_output', 'ops_review', 'persist_draft'],
    tools: ['get_batch_execution', 'get_dq_rule_results', 'get_dq_metrics'],
    disclaimer: 'Advisory only — cannot execute remediation or release blocked cycles.',
  },
  2: {
    id: 2,
    label: 'Feature Analysis',
    shortName: 'Feature Analysis',
    backendContext: 'feature_analysis',
    accent: 'feature',
    labPath: '/labs/operations/features',
    nodes: ['load_feature_stats', 'compare_baseline', 'draft_docs', 'validate_output', 'ml_review', 'persist_draft'],
    tools: ['get_feature_stats', 'get_baseline', 'rag_feature_catalog'],
    disclaimer: 'Advisory only — cannot mutate the feature store.',
  },
  3: {
    id: 3,
    label: 'Fraud Analysis',
    shortName: 'Fraud Analysis',
    backendContext: 'fraud_investigation',
    accent: 'fraud',
    labPath: '/labs/case-investigation',
    nodes: ['load_case', 'assemble_evidence', 'draft_narrative', 'recommend_priority', 'validate_output', 'persist_draft'],
    tools: ['get_scores', 'get_shap', 'get_rule_hits'],
    disclaimer: 'Advisory only — cannot declare final fraud.',
  },
  4: {
    id: 4,
    label: 'Anomaly Analysis',
    shortName: 'Anomaly Analysis',
    backendContext: 'anomaly_investigation',
    accent: 'anomaly',
    labPath: '/labs/case-investigation',
    nodes: ['load_anomaly', 'compare_peer', 'explain', 'assemble_output', 'validate_output', 'persist_draft'],
    disclaimer: 'Advisory only — cannot declare final fraud.',
  },
  5: {
    id: 5,
    label: 'Forecast Explanation',
    shortName: 'Forecast Explanation',
    backendContext: 'forecast_explanation',
    accent: 'forecast',
    labPath: '/labs/forecast',
    nodes: ['load_forecast', 'load_actuals', 'explain_variance', 'assemble_output', 'validate_output', 'persist_draft'],
    disclaimer: 'Explains variance — does not recompute forecast numbers.',
  },
  6: {
    id: 6,
    label: 'Customer Communication',
    shortName: 'Customer Communication',
    backendContext: 'customer_communication',
    accent: 'comm',
    labPath: '/labs/communication',
    nodes: ['preflight', 'select_template', 'fill_draft', 'assemble_output', 'guardrail_check', 'business_approval', 'persist_draft'],
    disclaimer: 'Drafts only — dispatch requires human approval.',
  },
  7: {
    id: 7,
    label: 'Workflow Coordination',
    shortName: 'Workflow Coordination',
    backendContext: 'case_workflow',
    accent: 'workflow',
    labPath: '/labs/case-investigation',
    nodes: ['preflight', 'run_upstream_investigations', 'run_coordinator', 'refresh_upstream', 'assemble_output', 'validate_output', 'human_review', 'persist_workflow'],
    conceptualTools: ['enrich', 'route', 'track', 'escalate'],
    disclaimer: 'Coordinates workflow — human adjudication required.',
  },
  8: {
    id: 8,
    label: 'Model Validation',
    shortName: 'Model Validation',
    backendContext: 'model_validation',
    accent: 'validation',
    labPath: '/labs/operations/validation',
    nodes: ['load_eval', 'compare_thresholds', 'draft_evidence', 'validate_output', 'model_risk_review', 'persist_draft'],
    tools: ['get_model_evaluation', 'get_thresholds', 'get_feature_analysis_ref'],
    disclaimer: 'Advisory only — cannot promote a model.',
  },
  9: {
    id: 9,
    label: 'Reporting',
    shortName: 'Reporting',
    backendContext: 'reporting',
    accent: 'reporting',
    labPath: '/labs/reporting',
    nodes: ['load_report_data', 'draft_narrative', 'reporting_review', 'persist_draft'],
    disclaimer: 'Generates report narratives — requires reporting-owner approval.',
  },
}

export const AGENT_IDS: AgentId[] = [1, 2, 3, 4, 5, 6, 7, 8, 9]

export const AGENT_ACCENT_CLASSES: Record<AgentAccent, string> = {
  batch: 'text-cyan-300 border-cyan-400/30 bg-cyan-400/10',
  feature: 'text-emerald-300 border-emerald-400/30 bg-emerald-400/10',
  fraud: 'text-agent-fraud border-agent-fraud/30 bg-agent-fraud/10',
  anomaly: 'text-agent-anomaly border-agent-anomaly/30 bg-agent-anomaly/10',
  forecast: 'text-agent-forecast border-agent-forecast/30 bg-agent-forecast/10',
  comm: 'text-agent-comm border-agent-comm/30 bg-agent-comm/10',
  workflow: 'text-agent-workflow border-agent-workflow/30 bg-agent-workflow/10',
  validation: 'text-amber-300 border-amber-400/30 bg-amber-400/10',
  reporting: 'text-agent-reporting border-agent-reporting/30 bg-agent-reporting/10',
}

export const AGENT_BORDER_IDLE: Record<AgentAccent, string> = {
  batch: 'border-cyan-400/20',
  feature: 'border-emerald-400/20',
  fraud: 'border-agent-fraud/20',
  anomaly: 'border-agent-anomaly/20',
  forecast: 'border-agent-forecast/20',
  comm: 'border-agent-comm/20',
  workflow: 'border-agent-workflow/20',
  validation: 'border-amber-400/20',
  reporting: 'border-agent-reporting/20',
}

export const AGENT_BORDER_ACTIVE: Record<AgentAccent, string> = {
  batch: 'border-cyan-400',
  feature: 'border-emerald-400',
  fraud: 'border-agent-fraud',
  anomaly: 'border-agent-anomaly',
  forecast: 'border-agent-forecast',
  comm: 'border-agent-comm',
  workflow: 'border-agent-workflow',
  validation: 'border-amber-400',
  reporting: 'border-agent-reporting',
}

export const AGENT_BORDER_COMPLETED: Record<AgentAccent, string> = {
  batch: 'border-cyan-400/80',
  feature: 'border-emerald-400/80',
  fraud: 'border-agent-fraud/80',
  anomaly: 'border-agent-anomaly/80',
  forecast: 'border-agent-forecast/80',
  comm: 'border-agent-comm/80',
  workflow: 'border-agent-workflow/80',
  validation: 'border-amber-400/80',
  reporting: 'border-agent-reporting/80',
}

export const AGENT_BG_IDLE: Record<AgentAccent, string> = {
  batch: 'bg-cyan-400/5',
  feature: 'bg-emerald-400/5',
  fraud: 'bg-agent-fraud/5',
  anomaly: 'bg-agent-anomaly/5',
  forecast: 'bg-agent-forecast/5',
  comm: 'bg-agent-comm/5',
  workflow: 'bg-agent-workflow/5',
  validation: 'bg-amber-400/5',
  reporting: 'bg-agent-reporting/5',
}

export const AGENT_BG_ACTIVE: Record<AgentAccent, string> = {
  batch: 'bg-cyan-400/15',
  feature: 'bg-emerald-400/15',
  fraud: 'bg-agent-fraud/15',
  anomaly: 'bg-agent-anomaly/15',
  forecast: 'bg-agent-forecast/15',
  comm: 'bg-agent-comm/15',
  workflow: 'bg-agent-workflow/15',
  validation: 'bg-amber-400/15',
  reporting: 'bg-agent-reporting/15',
}

export const AGENT_BG_COMPLETED: Record<AgentAccent, string> = {
  batch: 'bg-cyan-400/10',
  feature: 'bg-emerald-400/10',
  fraud: 'bg-agent-fraud/10',
  anomaly: 'bg-agent-anomaly/10',
  forecast: 'bg-agent-forecast/10',
  comm: 'bg-agent-comm/10',
  workflow: 'bg-agent-workflow/10',
  validation: 'bg-amber-400/10',
  reporting: 'bg-agent-reporting/10',
}

export const AGENT_CHIP_CLASSES: Record<AgentAccent, string> = {
  batch: 'bg-cyan-400/15 text-cyan-300',
  feature: 'bg-emerald-400/15 text-emerald-300',
  fraud: 'bg-agent-fraud/15 text-agent-fraud',
  anomaly: 'bg-agent-anomaly/15 text-agent-anomaly',
  forecast: 'bg-agent-forecast/15 text-agent-forecast',
  comm: 'bg-agent-comm/15 text-agent-comm',
  workflow: 'bg-agent-workflow/15 text-agent-workflow',
  validation: 'bg-amber-400/15 text-amber-300',
  reporting: 'bg-agent-reporting/15 text-agent-reporting',
}

export const AGENT_BADGE_CLASSES: Record<AgentAccent, string> = {
  batch: 'bg-cyan-400/20 text-cyan-300',
  feature: 'bg-emerald-400/20 text-emerald-300',
  fraud: 'bg-agent-fraud/20 text-agent-fraud',
  anomaly: 'bg-agent-anomaly/20 text-agent-anomaly',
  forecast: 'bg-agent-forecast/20 text-agent-forecast',
  comm: 'bg-agent-comm/20 text-agent-comm',
  workflow: 'bg-agent-workflow/20 text-agent-workflow',
  validation: 'bg-amber-400/20 text-amber-300',
  reporting: 'bg-agent-reporting/20 text-agent-reporting',
}

export const AGENT_GLOW_CSS: Record<AgentAccent, string> = {
  batch: '#22d3ee',
  feature: '#34d399',
  fraud: 'var(--color-agent-fraud)',
  anomaly: 'var(--color-agent-anomaly)',
  forecast: 'var(--color-agent-forecast)',
  comm: 'var(--color-agent-comm)',
  workflow: 'var(--color-agent-workflow)',
  validation: '#fbbf24',
  reporting: 'var(--color-agent-reporting)',
}
