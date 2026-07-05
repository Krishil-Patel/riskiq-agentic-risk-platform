CREATE TABLE fraud_case (
  case_id            TEXT NOT NULL,
  entity_id          TEXT NOT NULL,
  risk_tier          TEXT NOT NULL,
  batch_execution_id TEXT NOT NULL,
  case_status        TEXT NOT NULL DEFAULT 'open',

  sla_due_at         TEXT NOT NULL,
  sla_tier           TEXT NOT NULL,
  evidence_status    TEXT NOT NULL DEFAULT 'missing',
  assigned_queue     TEXT,

  fraud_score        REAL NOT NULL,
  anomaly_score      REAL NOT NULL,

  shap_velocity_24h               REAL,
  shap_new_device                 REAL,
  shap_amount_zscore              REAL,
  shap_geo_distance_km            REAL,
  shap_merchant_category_mismatch REAL,

  baseline_txn_amount_daily_mean REAL,
  baseline_txn_amount_daily_std  REAL,
  baseline_txn_count_daily_mean  REAL,
  baseline_txn_count_daily_std   REAL,

  peer_segment         TEXT,
  peer_median_daily    REAL,
  peer_p95_daily       REAL,

  customer_first_name  TEXT,
  customer_last_name   TEXT,
  customer_email       TEXT,

  CONSTRAINT pk_fraud_case
    PRIMARY KEY (case_id),

  CONSTRAINT chk_fraud_case_risk_tier
    CHECK (risk_tier IN ('Tier1', 'Tier2', 'Tier3', 'Tier4')),

  CONSTRAINT chk_fraud_case_status
    CHECK (case_status IN ('open', 'in_progress', 'closed', 'escalated')),

  CONSTRAINT chk_fraud_case_sla_tier
    CHECK (sla_tier IN ('Tier1', 'Tier2', 'Tier3', 'Tier4')),

  CONSTRAINT chk_fraud_case_evidence_status
    CHECK (evidence_status IN ('complete', 'partial', 'missing')),

  CONSTRAINT chk_fraud_score
    CHECK (fraud_score >= 0.0 AND fraud_score <= 1.0),

  CONSTRAINT chk_anomaly_score
    CHECK (anomaly_score >= 0.0 AND anomaly_score <= 1.0),

  CONSTRAINT chk_baseline_amount_std
    CHECK (baseline_txn_amount_daily_std IS NULL OR baseline_txn_amount_daily_std >= 0.0),

  CONSTRAINT chk_baseline_count_std
    CHECK (baseline_txn_count_daily_std IS NULL OR baseline_txn_count_daily_std >= 0.0)
);

CREATE TABLE batch_execution (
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

  CONSTRAINT pk_batch_execution
    PRIMARY KEY (execution_id),

  CONSTRAINT chk_batch_execution_status
    CHECK (status IN ('succeeded', 'failed', 'held'))
);

CREATE TABLE dq_rule_result (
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

  CONSTRAINT pk_dq_rule_result
    PRIMARY KEY (execution_id, rule_id),

  CONSTRAINT fk_dq_rule_result_execution
    FOREIGN KEY (execution_id)
    REFERENCES batch_execution(execution_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_dq_rule_result_status
    CHECK (status IN ('passed', 'failed', 'warn')),

  CONSTRAINT chk_dq_rule_result_severity
    CHECK (severity IN ('low', 'medium', 'high', 'critical'))
);

CREATE TABLE feature_definition (
  feature_name   TEXT NOT NULL,
  description    TEXT NOT NULL,
  data_type      TEXT NOT NULL,
  source_table   TEXT,

  CONSTRAINT pk_feature_definition
    PRIMARY KEY (feature_name)
);

CREATE TABLE feature_stats_snapshot (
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
    ON DELETE CASCADE,

  CONSTRAINT chk_feature_snapshot_kind
    CHECK (snapshot_kind IN ('baseline', 'current'))
);

CREATE TABLE model_experiment (
  experiment_id      TEXT NOT NULL,
  model_version      TEXT NOT NULL,
  feature_set        TEXT NOT NULL,
  training_data_ref  TEXT NOT NULL,
  status             TEXT NOT NULL,

  CONSTRAINT pk_model_experiment
    PRIMARY KEY (experiment_id),

  CONSTRAINT chk_model_experiment_status
    CHECK (status IN ('running', 'completed', 'failed'))
);

CREATE TABLE model_evaluation (
  model_version  TEXT NOT NULL,
  experiment_id  TEXT NOT NULL,
  metric_set     TEXT NOT NULL,
  metrics_json   TEXT NOT NULL,
  evaluated_at   TEXT NOT NULL,

  CONSTRAINT pk_model_evaluation
    PRIMARY KEY (model_version, experiment_id, metric_set),

  CONSTRAINT fk_model_evaluation_experiment
    FOREIGN KEY (experiment_id)
    REFERENCES model_experiment(experiment_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_model_evaluation_metric_set
    CHECK (metric_set IN ('train', 'validation', 'test', 'backtest'))
);

CREATE TABLE model_threshold (
  model_name       TEXT NOT NULL,
  thresholds_json  TEXT NOT NULL,
  approved_by      TEXT NOT NULL,
  approved_at      TEXT NOT NULL,

  CONSTRAINT pk_model_threshold
    PRIMARY KEY (model_name)
);

CREATE TABLE case_anomaly (
  case_id        TEXT NOT NULL,
  alert_id       TEXT NOT NULL,
  feature        TEXT NOT NULL,
  observed_value REAL NOT NULL,
  expected_min   REAL,
  expected_max   REAL,

  CONSTRAINT pk_case_anomaly
    PRIMARY KEY (case_id),

  CONSTRAINT fk_case_anomaly_fraud_case
    FOREIGN KEY (case_id)
    REFERENCES fraud_case(case_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_case_anomaly_range
    CHECK (
      expected_min IS NULL
      OR expected_max IS NULL
      OR expected_min <= expected_max
    )
);

CREATE TABLE case_rule_hit (
  case_id     TEXT NOT NULL,
  rule_id     TEXT NOT NULL,
  rule_name   TEXT NOT NULL,
  severity    TEXT NOT NULL,
  description TEXT,

  CONSTRAINT pk_case_rule_hit
    PRIMARY KEY (case_id, rule_id),

  CONSTRAINT fk_case_rule_hit_fraud_case
    FOREIGN KEY (case_id)
    REFERENCES fraud_case(case_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_case_rule_hit_severity
    CHECK (severity IN ('low', 'medium', 'high', 'critical'))
);

CREATE TABLE case_transaction (
  case_id   TEXT NOT NULL,
  txn_id    TEXT NOT NULL,
  amount    REAL NOT NULL,
  channel   TEXT NOT NULL,
  device_id TEXT NOT NULL,
  txn_ts    TEXT NOT NULL,

  CONSTRAINT pk_case_transaction
    PRIMARY KEY (case_id, txn_id),

  CONSTRAINT fk_case_transaction_fraud_case
    FOREIGN KEY (case_id)
    REFERENCES fraud_case(case_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_case_transaction_amount
    CHECK (amount >= 0.0),

  CONSTRAINT chk_case_transaction_channel
    CHECK (channel IN ('mobile', 'web', 'branch', 'atm', 'api'))
);

CREATE TABLE case_workflow_field (
  case_id          TEXT NOT NULL,
  field_name       TEXT NOT NULL,
  field_value      TEXT,
  field_value_type TEXT NOT NULL DEFAULT 'string',
  updated_at       TEXT NOT NULL,
  updated_by       TEXT NOT NULL,

  CONSTRAINT pk_case_workflow_field
    PRIMARY KEY (case_id, field_name),

  CONSTRAINT fk_case_workflow_field_fraud_case
    FOREIGN KEY (case_id)
    REFERENCES fraud_case(case_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_case_workflow_field_type
    CHECK (field_value_type IN ('string', 'number', 'boolean', 'date', 'json', 'null'))
);

CREATE TABLE investigation_activity (
  activity_id  TEXT NOT NULL,
  case_id      TEXT NOT NULL,
  actor_type   TEXT NOT NULL,
  actor_id     TEXT,
  action       TEXT NOT NULL,
  payload_json TEXT,
  created_at   TEXT NOT NULL,

  CONSTRAINT pk_investigation_activity
    PRIMARY KEY (activity_id),

  CONSTRAINT fk_investigation_activity_fraud_case
    FOREIGN KEY (case_id)
    REFERENCES fraud_case(case_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_investigation_activity_actor_type
    CHECK (actor_type IN ('workflow-agent', 'analyst', 'system'))
);

CREATE TABLE forecast_run (
  forecast_run_id    TEXT NOT NULL,
  batch_execution_id TEXT NOT NULL,
  horizon            TEXT NOT NULL,
  metric             TEXT NOT NULL,
  unit               TEXT NOT NULL,
  produced_at        TEXT NOT NULL,
  status             TEXT NOT NULL DEFAULT 'produced',

  CONSTRAINT pk_forecast_run
    PRIMARY KEY (forecast_run_id),

  CONSTRAINT chk_forecast_run_horizon
    CHECK (horizon IN ('daily', 'monthly')),

  CONSTRAINT chk_forecast_run_status
    CHECK (status IN ('produced', 'reconciled', 'archived'))
);

CREATE TABLE forecast_point (
  forecast_run_id TEXT NOT NULL,
  period          TEXT NOT NULL,
  forecast_value  REAL NOT NULL,

  CONSTRAINT pk_forecast_point
    PRIMARY KEY (forecast_run_id, period),

  CONSTRAINT fk_forecast_point_run
    FOREIGN KEY (forecast_run_id)
    REFERENCES forecast_run(forecast_run_id)
    ON DELETE CASCADE
);

CREATE TABLE forecast_actual (
  forecast_run_id         TEXT NOT NULL,
  period                  TEXT NOT NULL,
  actual_value            REAL NOT NULL,
  reconciliation_status   TEXT NOT NULL DEFAULT 'pending',
  reconciled_at           TEXT,

  CONSTRAINT pk_forecast_actual
    PRIMARY KEY (forecast_run_id, period),

  CONSTRAINT fk_forecast_actual_run
    FOREIGN KEY (forecast_run_id)
    REFERENCES forecast_run(forecast_run_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_forecast_actual_reconciliation_status
    CHECK (reconciliation_status IN ('reconciled', 'partial', 'pending'))
);

CREATE TABLE forecast_driver (
  forecast_run_id      TEXT NOT NULL,
  driver_id            TEXT NOT NULL,
  driver_name            TEXT NOT NULL,
  attributed_variance  REAL NOT NULL,
  attribution_pct      REAL,
  rank                 INTEGER NOT NULL,

  CONSTRAINT pk_forecast_driver
    PRIMARY KEY (forecast_run_id, driver_id),

  CONSTRAINT fk_forecast_driver_run
    FOREIGN KEY (forecast_run_id)
    REFERENCES forecast_run(forecast_run_id)
    ON DELETE CASCADE
);

CREATE TABLE forecast_explanation_draft (
  forecast_run_id TEXT NOT NULL,
  horizon         TEXT NOT NULL,
  draft_json      TEXT NOT NULL,
  updated_at      TEXT NOT NULL,
  updated_by      TEXT NOT NULL,

  CONSTRAINT pk_forecast_explanation_draft
    PRIMARY KEY (forecast_run_id, horizon),

  CONSTRAINT fk_forecast_explanation_draft_run
    FOREIGN KEY (forecast_run_id)
    REFERENCES forecast_run(forecast_run_id)
    ON DELETE CASCADE,

  CONSTRAINT chk_forecast_explanation_draft_horizon
    CHECK (horizon IN ('daily', 'monthly'))
);

CREATE TABLE report_narrative_draft (
  report_id    TEXT NOT NULL,
  draft_json   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  updated_by   TEXT NOT NULL,

  CONSTRAINT pk_report_narrative_draft
    PRIMARY KEY (report_id)
);

CREATE TABLE batch_incident_draft (
  execution_id TEXT NOT NULL,
  draft_json   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  updated_by   TEXT NOT NULL,

  CONSTRAINT pk_batch_incident_draft
    PRIMARY KEY (execution_id),

  CONSTRAINT fk_batch_incident_execution
    FOREIGN KEY (execution_id)
    REFERENCES batch_execution(execution_id)
    ON DELETE CASCADE
);

CREATE TABLE feature_analysis_draft (
  feature_set      TEXT NOT NULL,
  publication_id   TEXT NOT NULL,
  draft_json       TEXT NOT NULL,
  updated_at       TEXT NOT NULL,
  updated_by       TEXT NOT NULL,

  CONSTRAINT pk_feature_analysis_draft
    PRIMARY KEY (feature_set, publication_id)
);

CREATE TABLE model_validation_draft (
  model_version    TEXT NOT NULL,
  experiment_id    TEXT NOT NULL,
  draft_json       TEXT NOT NULL,
  updated_at       TEXT NOT NULL,
  updated_by       TEXT NOT NULL,

  CONSTRAINT pk_model_validation_draft
    PRIMARY KEY (model_version, experiment_id),

  CONSTRAINT fk_model_validation_experiment
    FOREIGN KEY (experiment_id)
    REFERENCES model_experiment(experiment_id)
    ON DELETE CASCADE
);
