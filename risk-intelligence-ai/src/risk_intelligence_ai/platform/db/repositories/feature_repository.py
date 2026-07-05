from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class FeatureRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path

    def list_feature_sets(self) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                """
                SELECT DISTINCT feature_set, publication_id, snapshot_kind, captured_at
                FROM feature_stats_snapshot
                ORDER BY captured_at DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_feature_stats(self, feature_set: str, publication_id: str | None = None) -> list[dict]:
        publication_filter = (
            f"AND publication_id = {sql_literal(publication_id)}" if publication_id is not None else ""
        )
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT
                    feature_name,
                    mean_val,
                    std_val,
                    null_rate,
                    cardinality,
                    min_val,
                    max_val,
                    sample_count
                FROM feature_stats_snapshot
                WHERE feature_set = {sql_literal(feature_set)}
                  AND snapshot_kind = 'current'
                  {publication_filter}
                ORDER BY feature_name
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_baseline(self, feature_set: str) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT
                    feature_name,
                    mean_val,
                    std_val,
                    null_rate,
                    cardinality,
                    min_val,
                    max_val,
                    sample_count
                FROM feature_stats_snapshot
                WHERE feature_set = {sql_literal(feature_set)}
                  AND snapshot_kind = 'baseline'
                ORDER BY feature_name
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_feature_definitions(self, feature_names: list[str]) -> list[dict]:
        if not feature_names:
            return []
        names = ", ".join(sql_literal(name) for name in feature_names)
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT feature_name, description, data_type, source_table
                FROM feature_definition
                WHERE feature_name IN ({names})
                ORDER BY feature_name
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def list_feature_definitions(self) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                """
                SELECT feature_name, description, data_type, source_table
                FROM feature_definition
                ORDER BY feature_name
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def save_analysis_draft(
        self,
        feature_set: str,
        publication_id: str | None,
        output: dict,
        *,
        updated_by: str = "feature-analysis-agent",
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO feature_analysis_draft (
                    feature_set, publication_id, draft_json, updated_at, updated_by
                ) VALUES (
                    {sql_literal(feature_set)},
                    {sql_literal(publication_id or '')},
                    {sql_literal(serialized)},
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(feature_set, publication_id) DO UPDATE SET
                    draft_json = excluded.draft_json,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_analysis_draft(self, feature_set: str, publication_id: str | None) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT draft_json
                FROM feature_analysis_draft
                WHERE feature_set = {sql_literal(feature_set)}
                  AND publication_id = {sql_literal(publication_id or '')}
                """
            ).fetchone()
            if row is None or row["draft_json"] is None:
                return None
            return json.loads(row["draft_json"])
        finally:
            conn.close()
