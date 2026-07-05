from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from risk_intelligence_ai.app.bootstrap import reset_bootstrap
from risk_intelligence_ai.app.dependency_container import DependencyContainer
from risk_intelligence_ai.contexts.batch_control.domain.models import BatchIncidentDraft, DatasetImpact
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import (
    reset_repositories as reset_batch_control_repositories,
)
from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyEvidenceItem,
    AnomalyExplanationDraft,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import (
    reset_repositories as reset_anomaly_repositories,
)
from risk_intelligence_ai.contexts.case_workflow.agents._deps import reset_coordinator_deps
from risk_intelligence_ai.contexts.case_workflow.agents.coordinator import reset_coordinator_agent
from risk_intelligence_ai.contexts.case_workflow.domain.models import CoordinationSummaryDraft
from risk_intelligence_ai.contexts.customer_communication.domain.models import MessageDraft
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import (
    reset_repositories as reset_workflow_repositories,
)
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    reset_repositories as reset_customer_comm_repositories,
)
from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverSummary,
    ForecastExplanationDraft,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    reset_repositories as reset_forecast_repositories,
)
from risk_intelligence_ai.contexts.feature_analysis.domain.models import (
    FeatureAnalysisDraft,
)
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import (
    reset_repositories as reset_feature_analysis_repositories,
)
from risk_intelligence_ai.contexts.model_validation.domain.models import (
    ModelValidationDraft,
)
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import (
    reset_repositories as reset_model_validation_repositories,
)
from risk_intelligence_ai.contexts.reporting.domain.models import KeyMovement, ReportNarrativeDraft
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import (
    reset_repositories as reset_reporting_repositories,
)
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    ContributingFactor,
    NarrativeDraft,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import reset_repositories
from risk_intelligence_ai.platform.db.session import init_db, seed_db

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _disable_live_cognee_and_llm_by_default(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "false")
    monkeypatch.setenv("COGNEE_RECALL_TOP_K", "1")
    monkeypatch.setenv("COGNEE_ASYNC_REMEMBER", "false")


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "case.db"
    checkpoint_path = tmp_path / "checkpoints.db"

    from risk_intelligence_ai.app import settings as settings_module
    from risk_intelligence_ai.platform.langgraph import checkpointer as checkpointer_module

    monkeypatch.setattr(settings_module, "PROJECT_ROOT", PROJECT_ROOT)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("CHECKPOINT_PATH", str(checkpoint_path))
    monkeypatch.setenv("SCHEMA_PATH", str(PROJECT_ROOT / "data" / "schema.sql"))
    monkeypatch.setenv("SEED_PATH", str(PROJECT_ROOT / "data" / "seed.sql"))
    monkeypatch.setenv("COGNEE_ENABLED", "false")
    checkpointer_module.reset_checkpointer()

    reset_repositories()
    reset_batch_control_repositories()
    reset_anomaly_repositories()
    reset_workflow_repositories()
    reset_customer_comm_repositories()
    reset_forecast_repositories()
    reset_feature_analysis_repositories()
    reset_model_validation_repositories()
    reset_reporting_repositories()
    reset_coordinator_deps()
    reset_coordinator_agent()
    reset_bootstrap()

    init_db(db_path)
    seed_db(db_path)

    DependencyContainer(db_path=db_path)

    yield {"db_path": db_path, "checkpoint_path": checkpoint_path}

    reset_repositories()
    reset_batch_control_repositories()
    reset_anomaly_repositories()
    reset_workflow_repositories()
    reset_customer_comm_repositories()
    reset_forecast_repositories()
    reset_feature_analysis_repositories()
    reset_model_validation_repositories()
    reset_reporting_repositories()
    reset_coordinator_deps()
    reset_coordinator_agent()
    reset_bootstrap()
    checkpointer_module.reset_checkpointer()


@pytest.fixture
def mock_batch_incident():
    draft = BatchIncidentDraft(
        summary="Daily feature and scoring batch is on hold due to failed DQ controls.",
        probable_root_cause="DQ validation detected null-rate and duplicate-key breaches in curated transaction inputs.",
        recommended_actions=[
            "Inspect upstream enrichment output for null payment amounts.",
            "Validate duplicate transaction handling before re-running downstream scoring.",
        ],
        affected_datasets=[
            DatasetImpact(
                dataset_name="transactions_curated",
                affected_records=1530,
                failed_rule_ids=["DQ-001", "DQ-002"],
            ),
            DatasetImpact(
                dataset_name="customer_features",
                affected_records=50,
                failed_rule_ids=["DQ-003"],
            ),
        ],
        failed_rule_ids=["DQ-001", "DQ-002", "DQ-003"],
    )
    with patch(
        "risk_intelligence_ai.contexts.batch_control.graph.nodes.draft_incident.run_narrator_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def batch_control_graph(tmp_db, mock_batch_incident):
    from risk_intelligence_ai.contexts.batch_control.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_feature_analysis():
    draft = FeatureAnalysisDraft(
        candidate_features=["txn_velocity_24h", "new_device_ratio", "merchant_category_entropy"],
        documentation_md="""# Feature Analysis

- txn_velocity_24h shows elevated mean relative to baseline.
- new_device_ratio null-rate breached the monitoring threshold.
- merchant_category_entropy shifted enough to warrant engineering review.""",
    )
    with patch(
        "risk_intelligence_ai.contexts.feature_analysis.graph.nodes.draft_docs.run_narrator_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def feature_analysis_graph(tmp_db, mock_feature_analysis):
    from risk_intelligence_ai.contexts.feature_analysis.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_model_validation():
    draft = ModelValidationDraft(
        evidence_pack="""# Validation Evidence

- Test-set AUC is below threshold.
- PSI exceeds the approved maximum.
- Feature drift flags remain open from the linked feature analysis.""",
        recommendation="reject",
    )
    with patch(
        "risk_intelligence_ai.contexts.model_validation.graph.nodes.draft_evidence.run_narrator_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def model_validation_graph(tmp_db, mock_model_validation):
    from risk_intelligence_ai.contexts.model_validation.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_narrative():
    draft = NarrativeDraft(
        summary="Elevated fraud indicators require analyst review.",
        contributing_factors=[
            ContributingFactor(
                factor="scores",
                source="score",
                citation="evidences-scores",
            )
        ],
        draft_narrative="Multiple risk signals observed; no determination made.",
    )
    with patch(
        "risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.draft_narrative.run_narrative_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def fraud_graph(tmp_db, mock_narrative):
    from risk_intelligence_ai.contexts.fraud_investigation.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_explainer():
    draft = AnomalyExplanationDraft(
        explanation="Payment frequency and amount differ from baseline and peer norms.",
        likely_cause_class="mixed_signals",
        confidence_qualitative="medium",
        evidence=[
            AnomalyEvidenceItem(
                evidence_type="baseline_comparison",
                feature="txn_amount_daily",
                observation="Observed daily amount exceeds baseline range.",
                citation="evidences-baselines",
            )
        ],
    )
    with patch(
        "risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.explain.run_explainer_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def anomaly_graph(tmp_db, mock_explainer):
    from risk_intelligence_ai.contexts.anomaly_investigation.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_composer():
    draft = MessageDraft(
        placeholders_filled={
            "customer_name": "Jordan",
            "activity_summary": "We noticed recent payment activity on your account.",
            "requested_action": "Please confirm whether you authorized the recent web payment.",
        }
    )
    with patch(
        "risk_intelligence_ai.contexts.customer_communication.graph.nodes.fill_draft.run_composer_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def customer_comm_graph(tmp_db, mock_composer):
    from risk_intelligence_ai.contexts.customer_communication.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_coordinator():
    draft = CoordinationSummaryDraft(
        summary="Case package ready for analyst adjudication with routing and evidence gaps noted.",
    )
    with patch(
        "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator.run_coordinator_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def mock_forecast_explainer():
    draft = ForecastExplanationDraft(
        drivers=[
            DriverSummary(
                driver_id="drv_web_channel",
                driver_name="web_channel_surge",
                attributed_variance=-1800,
                narrative="Web channel volume was lower than forecast on 2025-06-18.",
            ),
            DriverSummary(
                driver_id="drv_seasonality",
                driver_name="mid_week_seasonality",
                attributed_variance=-400,
                narrative="Mid-week seasonality contributed to the shortfall.",
            ),
        ],
        seasonality_notes="Mid-week seasonality remained within expected bounds except on 2025-06-18.",
        variance_summary=(
            "Forecast exceeded actuals by 2560 transactions on 2025-06-18, "
            "with web channel surge as the primary driver."
        ),
        narrative=(
            "Daily transaction count undershot forecast on 2025-06-18. "
            "Authoritative driver attributions point to web channel volume and seasonality."
        ),
    )
    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.explain_variance.run_explainer_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def forecast_graph(tmp_db, mock_forecast_explainer):
    from risk_intelligence_ai.contexts.forecast_explanation.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def mock_narrator():
    draft = ReportNarrativeDraft(
        narrative=(
            "Daily transaction count for 2025-06-18 was 9840 versus forecast 12400. "
            "Web channel volume was the primary downward driver."
        ),
        key_movements=[
            KeyMovement(
                metric_id="txn_count",
                direction="down",
                magnitude="9840 vs prior 12400 count",
                period="2025-06-18",
                narrative="Actual transaction count was 9840 on 2025-06-18.",
            )
        ],
    )
    with patch(
        "risk_intelligence_ai.contexts.reporting.graph.nodes.draft_narrative.run_narrator_agent",
        return_value=draft,
    ):
        yield draft


@pytest.fixture
def reporting_graph(tmp_db, mock_narrator):
    from risk_intelligence_ai.contexts.reporting.graph.builder import build_graph

    return build_graph()


@pytest.fixture
def workflow_graph(tmp_db, mock_coordinator, fraud_graph, anomaly_graph):
    from risk_intelligence_ai.contexts.case_workflow.graph.builder import build_graph

    return build_graph()
