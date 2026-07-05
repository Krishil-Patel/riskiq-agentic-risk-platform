from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyCase,
    EvidenceItem,
)
from risk_intelligence_ai.contexts.anomaly_investigation.tools import evidence as evidence_tools
from risk_intelligence_ai.shared.security.tool_allowlist import is_anomaly_tool_allowed
from risk_intelligence_ai.shared.tools.evidence_runner import run_ordered_evidence_tools

if TYPE_CHECKING:
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger


class EvidenceToolFn(Protocol):
    def __call__(self, case: AnomalyCase) -> EvidenceItem | None: ...


EVIDENCE_TOOL_ORDER: tuple[str, ...] = (
    "get_anomaly",
    "get_baselines",
    "get_peer_stats",
    "get_history",
)

EVIDENCE_TOOL_IMPLS: dict[str, EvidenceToolFn] = {
    "get_anomaly": evidence_tools.get_anomaly,
    "get_baselines": evidence_tools.get_baselines,
    "get_peer_stats": evidence_tools.get_peer_stats,
    "get_history": evidence_tools.get_history,
}


def run_evidence_tools(
    case: AnomalyCase,
    *,
    audit_logger: AuditLogger | None = None,
) -> list[EvidenceItem]:
    return run_ordered_evidence_tools(
        case,
        order=EVIDENCE_TOOL_ORDER,
        impls=EVIDENCE_TOOL_IMPLS,
        is_allowed=is_anomaly_tool_allowed,
        audit_logger=audit_logger,
    )
