from __future__ import annotations

import os

from risk_intelligence_ai.contexts.feature_analysis.domain.models import FeatureAnalysisDraft
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_policy_repository
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.contexts.feature_analysis.prompts.documentation import (
    build_documentation_messages,
)
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)


def run(state: FeatureAnalysisState) -> FeatureAnalysisDraft:
    policy_id = f"feature_analysis_{state.prompt_version}"
    policy_text = get_policy_repository().get_policy_text(policy_id)
    llm = get_chat_model(state.model_name or os.environ["DEFAULT_MODEL_NAME"], temperature=0)
    return invoke_structured(
        llm,
        FeatureAnalysisDraft,
        build_documentation_messages(state),
        context=AgentInvocationContext(
            case_id=FEATURE_ANALYSIS_AUDIT_CASE_ID,
            run_id=state.run_id,
            thread_id=state.thread_id,
            prompt_version=state.prompt_version,
            retry_count=state.retry_count,
            policy_text=policy_text,
        ),
        middleware=[audit_llm_call_start, audit_llm_call_complete],
    )
