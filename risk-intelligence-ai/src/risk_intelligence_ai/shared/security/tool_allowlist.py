ALLOWED_EVIDENCE_TOOLS = frozenset({
    "get_scores",
    "get_shap",
    "get_baselines",
    "get_rule_hits",
    "get_anomaly",
    "get_customer_history",
})

ALLOWED_ANOMALY_EVIDENCE_TOOLS = frozenset({
    "get_anomaly",
    "get_baselines",
    "get_peer_stats",
    "get_history",
})

ALLOWED_WORKFLOW_TOOLS = frozenset({
    "get_case",
    "request_evidence",
    "update_case_status",
})

ALLOWED_CUSTOMER_COMM_TOOLS = frozenset({
    "get_approved_template",
    "get_case_summary",
    "rag_comms_policy",
})

ALLOWED_FORECAST_TOOLS = frozenset({
    "get_forecast",
    "get_actuals",
    "get_drivers",
})

ALLOWED_REPORTING_TOOLS = frozenset({
    "get_report_dataset",
    "get_metric_definitions",
})

ALLOWED_BATCH_CONTROL_TOOLS = frozenset({
    "get_batch_execution",
    "get_dq_rule_results",
    "get_dq_metrics",
})

ALLOWED_FEATURE_ANALYSIS_TOOLS = frozenset({
    "get_feature_stats",
    "get_baseline",
    "rag_feature_catalog",
})

ALLOWED_MODEL_VALIDATION_TOOLS = frozenset({
    "get_model_evaluation",
    "get_thresholds",
    "get_feature_analysis_ref",
})


def is_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_EVIDENCE_TOOLS


def is_anomaly_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_ANOMALY_EVIDENCE_TOOLS


def is_workflow_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_WORKFLOW_TOOLS


def is_customer_comm_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_CUSTOMER_COMM_TOOLS


def is_forecast_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_FORECAST_TOOLS


def is_reporting_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_REPORTING_TOOLS


def is_batch_control_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_BATCH_CONTROL_TOOLS


def is_feature_analysis_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_FEATURE_ANALYSIS_TOOLS


def is_model_validation_tool_allowed(tool_name: str) -> bool:
    return tool_name in ALLOWED_MODEL_VALIDATION_TOOLS
