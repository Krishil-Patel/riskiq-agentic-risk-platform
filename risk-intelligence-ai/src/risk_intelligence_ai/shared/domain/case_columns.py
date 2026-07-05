from __future__ import annotations

BASELINE_COLUMNS = (
    "baseline_txn_amount_daily_mean",
    "baseline_txn_amount_daily_std",
    "baseline_txn_count_daily_mean",
    "baseline_txn_count_daily_std",
)


def non_null_columns(case: object, columns: tuple[str, ...]) -> dict[str, float]:
    return {
        name: value
        for name in columns
        if (value := getattr(case, name)) is not None
    }
