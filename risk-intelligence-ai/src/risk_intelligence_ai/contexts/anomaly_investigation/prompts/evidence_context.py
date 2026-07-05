from __future__ import annotations

EVIDENCE_ID_ORDER: tuple[str, ...] = (
    "evidences-anomaly",
    "evidences-baselines",
    "evidences-peer",
    "evidences-history",
)

EVIDENCE_ITEM_EXAMPLE = (
    '{"evidence_type": "baseline_comparison", "feature": "txn_amount_daily", '
    '"observation": "Observed amount exceeds baseline mean.", "citation": "evidences-baselines"}'
)


def _evidence_sort_key(item: dict) -> tuple[int, str]:
    evidence_id = str(item.get("id", ""))
    try:
        return (EVIDENCE_ID_ORDER.index(evidence_id), evidence_id)
    except ValueError:
        return (len(EVIDENCE_ID_ORDER), evidence_id)


def order_evidence(evidence: list[dict]) -> list[dict]:
    return sorted(evidence, key=_evidence_sort_key)


def citation_ids(evidence: list[dict]) -> list[str]:
    return [str(item["id"]) for item in evidence if item.get("id")]


def shape_evidence_payload(item: dict) -> dict:
    shaped = {
        "id": item.get("id"),
        "source": item.get("source"),
        "kind": item.get("kind"),
        "payload": item.get("payload"),
    }
    payload = shaped.get("payload")
    if payload is None:
        return shaped
    if isinstance(payload, dict):
        shaped["payload"] = {k: v for k, v in payload.items() if v is not None}
    return shaped


def shape_evidence_for_prompt(evidence: list[dict]) -> list[dict]:
    return [shape_evidence_payload(item) for item in order_evidence(evidence)]
