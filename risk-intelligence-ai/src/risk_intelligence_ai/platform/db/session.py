from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
import sqlite3

from risk_intelligence_ai.app.settings import resolve_env_path


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, datetime):
        return f"'{value.strftime('%Y-%m-%d %H:%M:%S')}'"
    if isinstance(value, date):
        return f"'{value.strftime('%Y-%m-%d')}'"
    text = str(value).replace("'", "''")
    return f"'{text}'"


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or resolve_env_path("DATABASE_PATH")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    path = db_path or resolve_env_path("DATABASE_PATH")
    schema_path = resolve_env_path("SCHEMA_PATH")
    conn = get_conn(path)
    try:
        conn.executescript(schema_path.read_text())
        conn.commit()
    finally:
        conn.close()


def seed_db(db_path: Path | None = None) -> None:
    path = db_path or resolve_env_path("DATABASE_PATH")
    seed_path = resolve_env_path("SEED_PATH")
    conn = get_conn(path)
    try:
        conn.executescript(seed_path.read_text())
        conn.commit()
    finally:
        conn.close()


def migrate_domain_tables(db_path: Path | None = None) -> None:
    path = db_path or resolve_env_path("DATABASE_PATH")
    conn = get_conn(path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS batch_execution (
              execution_id       TEXT NOT NULL,
              pipeline_name      TEXT NOT NULL,
              status             TEXT NOT NULL,
              trigger_type       TEXT NOT NULL,
              started_at         TEXT NOT NULL,
              finished_at        TEXT,
              failed_stage       TEXT,
              records_processed  INTEGER NOT NULL DEFAULT 0,
              records_failed     INTEGER NOT NULL DEFAULT 0,
              hold_reason        TEXT,
              CONSTRAINT pk_batch_execution PRIMARY KEY (execution_id)
            );

            CREATE TABLE IF NOT EXISTS dq_rule_result (
              execution_id     TEXT NOT NULL,
              rule_id          TEXT NOT NULL,
              rule_name        TEXT NOT NULL,
              status           TEXT NOT NULL,
              severity         TEXT NOT NULL,
              dataset_name     TEXT NOT NULL,
              failed_records   INTEGER NOT NULL DEFAULT 0,
              threshold_value  REAL,
              observed_value   REAL,
              message          TEXT,
              CONSTRAINT pk_dq_rule_result PRIMARY KEY (execution_id, rule_id),
              CONSTRAINT fk_dq_rule_result_execution
                FOREIGN KEY (execution_id)
                REFERENCES batch_execution(execution_id)
                ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS feature_definition (
              feature_name   TEXT NOT NULL,
              description    TEXT NOT NULL,
              data_type      TEXT NOT NULL,
              source_table   TEXT,
              CONSTRAINT pk_feature_definition PRIMARY KEY (feature_name)
            );

            CREATE TABLE IF NOT EXISTS feature_stats_snapshot (
              feature_set     TEXT NOT NULL,
              publication_id  TEXT NOT NULL,
              snapshot_kind   TEXT NOT NULL,
              feature_name    TEXT NOT NULL,
              mean_val        REAL,
              std_val         REAL,
              null_rate       REAL NOT NULL,
              cardinality     INTEGER NOT NULL,
              min_val         REAL,
              max_val         REAL,
              sample_count    INTEGER NOT NULL,
              captured_at     TEXT NOT NULL,
              CONSTRAINT pk_feature_stats_snapshot
                PRIMARY KEY (feature_set, publication_id, snapshot_kind, feature_name),
              CONSTRAINT fk_feature_stats_definition
                FOREIGN KEY (feature_name)
                REFERENCES feature_definition(feature_name)
                ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS model_experiment (
              experiment_id      TEXT NOT NULL,
              model_version      TEXT NOT NULL,
              feature_set        TEXT NOT NULL,
              training_data_ref  TEXT NOT NULL,
              status             TEXT NOT NULL,
              CONSTRAINT pk_model_experiment PRIMARY KEY (experiment_id)
            );

            CREATE TABLE IF NOT EXISTS model_evaluation (
              model_version  TEXT NOT NULL,
              experiment_id  TEXT NOT NULL,
              metric_set     TEXT NOT NULL,
              metrics_json   TEXT NOT NULL,
              evaluated_at   TEXT NOT NULL,
              CONSTRAINT pk_model_evaluation PRIMARY KEY (model_version, experiment_id, metric_set),
              CONSTRAINT fk_model_evaluation_experiment
                FOREIGN KEY (experiment_id)
                REFERENCES model_experiment(experiment_id)
                ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS model_threshold (
              model_name       TEXT NOT NULL,
              thresholds_json  TEXT NOT NULL,
              approved_by      TEXT NOT NULL,
              approved_at      TEXT NOT NULL,
              CONSTRAINT pk_model_threshold PRIMARY KEY (model_name)
            );

            CREATE TABLE IF NOT EXISTS batch_incident_draft (
              execution_id TEXT NOT NULL,
              draft_json   TEXT NOT NULL,
              updated_at   TEXT NOT NULL,
              updated_by   TEXT NOT NULL,
              CONSTRAINT pk_batch_incident_draft PRIMARY KEY (execution_id),
              CONSTRAINT fk_batch_incident_execution
                FOREIGN KEY (execution_id)
                REFERENCES batch_execution(execution_id)
                ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS feature_analysis_draft (
              feature_set      TEXT NOT NULL,
              publication_id   TEXT NOT NULL,
              draft_json       TEXT NOT NULL,
              updated_at       TEXT NOT NULL,
              updated_by       TEXT NOT NULL,
              CONSTRAINT pk_feature_analysis_draft PRIMARY KEY (feature_set, publication_id)
            );

            CREATE TABLE IF NOT EXISTS model_validation_draft (
              model_version    TEXT NOT NULL,
              experiment_id    TEXT NOT NULL,
              draft_json       TEXT NOT NULL,
              updated_at       TEXT NOT NULL,
              updated_by       TEXT NOT NULL,
              CONSTRAINT pk_model_validation_draft PRIMARY KEY (model_version, experiment_id),
              CONSTRAINT fk_model_validation_experiment
                FOREIGN KEY (experiment_id)
                REFERENCES model_experiment(experiment_id)
                ON DELETE CASCADE
            );
            """
        )
        conn.commit()
    finally:
        conn.close()
