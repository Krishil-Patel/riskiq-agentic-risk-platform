from __future__ import annotations

from typing import Protocol


class CaseRepositoryProtocol(Protocol):
    def get_fraud_case(self, case_id: str) -> dict: ...

    def get_anomaly_case(self, case_id: str) -> dict: ...

    def get_workflow_case(self, case_id: str) -> dict: ...

    def update_workflow_fields(
        self,
        case_id: str,
        fields: dict[str, str],
        *,
        updated_by: str = "workflow-agent",
    ) -> None: ...

    def fetch_customer_history(self, case_id: str) -> list[dict]: ...


class DraftRepositoryProtocol(Protocol):
    def save_fraud_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "fraud-agent",
    ) -> None: ...

    def get_fraud_draft(self, case_id: str) -> dict | None: ...

    def save_anomaly_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "anomaly-agent",
    ) -> None: ...

    def get_anomaly_draft(self, case_id: str) -> dict | None: ...

    def save_workflow_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "workflow-agent",
    ) -> None: ...

    def get_workflow_draft(self, case_id: str) -> dict | None: ...

    def save_adjudication(
        self,
        case_id: str,
        outcome: dict,
        *,
        updated_by: str = "workflow-agent",
    ) -> None: ...

    def get_adjudication(self, case_id: str) -> dict | None: ...

    def save_customer_comm_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "customer-comm-agent",
    ) -> None: ...

    def get_customer_comm_draft(self, case_id: str) -> dict | None: ...


class ReportRepositoryProtocol(Protocol):
    def list_reports(self, *, limit: int = 100, offset: int = 0) -> list[dict]: ...

    def get_report_dataset(self, report_id: str) -> dict | None: ...

    def get_metric_definitions(self, report_id: str) -> list[dict]: ...

    def save_narrative_draft(
        self,
        report_id: str,
        output: dict,
        *,
        updated_by: str = "reporting-agent",
    ) -> None: ...

    def get_narrative_draft(self, report_id: str) -> dict | None: ...
