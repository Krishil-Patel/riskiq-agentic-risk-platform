from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from risk_intelligence_ai.contexts.batch_control.graph.builder import (
    build_graph as build_batch_control_graph,
)
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import (
    set_repositories as set_batch_control_repositories,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.builder import (
    build_graph as build_anomaly_graph,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import (
    set_repositories as set_anomaly_repositories,
)
from risk_intelligence_ai.contexts.case_workflow.agents._deps import (
    reset_coordinator_deps,
    set_upstream_graphs,
)
from risk_intelligence_ai.contexts.case_workflow.agents.coordinator import reset_coordinator_agent
from risk_intelligence_ai.contexts.case_workflow.graph.builder import (
    build_graph as build_workflow_graph,
)
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import (
    set_repositories as set_workflow_repositories,
)
from risk_intelligence_ai.contexts.customer_communication.graph.builder import (
    build_graph as build_customer_comm_graph,
)
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    set_repositories as set_customer_comm_repositories,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.builder import (
    build_graph as build_forecast_graph,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    set_repositories as set_forecast_repositories,
)
from risk_intelligence_ai.contexts.feature_analysis.graph.builder import (
    build_graph as build_feature_analysis_graph,
)
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import (
    set_repositories as set_feature_analysis_repositories,
)
from risk_intelligence_ai.contexts.model_validation.graph.builder import (
    build_graph as build_model_validation_graph,
)
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import (
    set_repositories as set_model_validation_repositories,
)
from risk_intelligence_ai.contexts.reporting.graph.builder import (
    build_graph as build_reporting_graph,
)
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import (
    set_repositories as set_reporting_repositories,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.builder import build_graph
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import (
    set_repositories,
)
from risk_intelligence_ai.platform.storage.factory import (
    create_audit_repository,
    create_batch_control_repository,
    create_case_repository,
    create_draft_repository,
    create_feature_repository,
    create_forecast_repository,
    create_model_repository,
    create_report_repository,
)
from risk_intelligence_ai.platform.db.session import migrate_domain_tables
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.db.repositories.template_repository import TemplateRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger


@dataclass
class DependencyContainer:
    db_path: Path | None = None

    def __post_init__(self) -> None:
        migrate_domain_tables(self.db_path)
        self.case_repository = create_case_repository(self.db_path)
        self.draft_repository = create_draft_repository(self.db_path)
        self.policy_repository = PolicyRepository()
        self.template_repository = TemplateRepository()
        self.audit_repository = create_audit_repository(self.db_path)
        self.audit_logger = AuditLogger(self.audit_repository)
        self.batch_control_repository = create_batch_control_repository(self.db_path)
        self.feature_repository = create_feature_repository(self.db_path)
        self.model_repository = create_model_repository(self.db_path)
        set_batch_control_repositories(
            batch_control_repository=self.batch_control_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        set_feature_analysis_repositories(
            feature_repository=self.feature_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        set_model_validation_repositories(
            model_repository=self.model_repository,
            feature_repository=self.feature_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        set_repositories(
            case_repository=self.case_repository,
            draft_repository=self.draft_repository,
            audit_logger=self.audit_logger,
        )
        set_anomaly_repositories(
            case_repository=self.case_repository,
            draft_repository=self.draft_repository,
            audit_logger=self.audit_logger,
        )
        set_workflow_repositories(
            case_repository=self.case_repository,
            draft_repository=self.draft_repository,
            audit_logger=self.audit_logger,
        )
        set_customer_comm_repositories(
            case_repository=self.case_repository,
            draft_repository=self.draft_repository,
            template_repository=self.template_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        self.forecast_repository = create_forecast_repository(self.db_path)
        set_forecast_repositories(
            forecast_repository=self.forecast_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        self.report_repository = create_report_repository(self.db_path)
        set_reporting_repositories(
            report_repository=self.report_repository,
            policy_repository=self.policy_repository,
            audit_logger=self.audit_logger,
        )
        set_upstream_graphs(
            fraud_graph_getter=self.get_fraud_graph,
            anomaly_graph_getter=self.get_anomaly_graph,
        )
        self.batch_control_graph = build_batch_control_graph()
        self.feature_analysis_graph = build_feature_analysis_graph()
        self.model_validation_graph = build_model_validation_graph()
        self.fraud_graph = build_graph()
        self.anomaly_graph = build_anomaly_graph()
        self.workflow_graph = build_workflow_graph()
        self.customer_comm_graph = build_customer_comm_graph()
        self.forecast_graph = build_forecast_graph()
        self.reporting_graph = build_reporting_graph()

    def get_batch_control_graph(self):
        return self.batch_control_graph

    def get_feature_analysis_graph(self):
        return self.feature_analysis_graph

    def get_model_validation_graph(self):
        return self.model_validation_graph

    def get_fraud_graph(self):
        return self.fraud_graph

    def get_anomaly_graph(self):
        return self.anomaly_graph

    def get_workflow_graph(self):
        return self.workflow_graph

    def get_customer_comm_graph(self):
        return self.customer_comm_graph

    def get_forecast_graph(self):
        return self.forecast_graph

    def get_reporting_graph(self):
        return self.reporting_graph
