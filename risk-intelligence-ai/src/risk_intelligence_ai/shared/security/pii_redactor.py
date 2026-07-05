from __future__ import annotations

import copy
import json
import re
from typing import Any

__SENSITIVE_KEYS = frozenset({
    "entity_id",
    "device_id",
    "txn_id",
    "case_id",
    "alert_id",
})

__MASK_PATTERN = re.compile(r"^(.{2}).*(.{2})$")


def __mask_scalar(value: str) -> str:
    if len(value) <= 4:
        return "***"
    match = __MASK_PATTERN.match(value)
    if match:
        return f"{match.group(1)}***{match.group(2)}"
    return "***"


def mask_pii(value: Any) -> Any:
    if isinstance(value, dict):
        return mask_pii_dict(value)
    if isinstance(value, list):
        return [mask_pii(item) for item in value]
    if isinstance(value, str):
        return value
    return value


def mask_pii_dict(data: dict[str, Any]) -> dict[str, Any]:
    masked = copy.deepcopy(data)
    for key, value in masked.items():
        if key in __SENSITIVE_KEYS and isinstance(value, str):
            masked[key] = __mask_scalar(value)
        elif isinstance(value, dict):
            masked[key] = mask_pii_dict(value)
        elif isinstance(value, list):
            masked[key] = [
                mask_pii_dict(item) if isinstance(item, dict) else item for item in value
            ]
    return masked


def format_masked_reference(*, label: str, body: dict[str, Any]) -> str:
    masked = mask_pii_dict(body)
    return (
        f"{label} reference for case {masked['case_id']}.\n"
        f"{json.dumps(masked, indent=2, default=str)}"
    )
