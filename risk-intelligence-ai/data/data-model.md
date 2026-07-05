# Risk Intelligence AI - Data Model

Source schema: `risk-intelligence-ai/data/schema.sql`

## Overview

This schema has five bounded domains:

- Case/Fraud Investigation domain
  - `fraud_case` (root)
  - `case_anomaly`, `case_rule_hit`, `case_transaction`, `case_workflow_field`, `investigation_activity` (children)
- Batch Control / Data Quality domain
  - `batch_execution` (root)
  - `dq_rule_result`, `batch_incident_draft` (children)
- Feature Analysis domain
  - `feature_definition` (catalog)
  - `feature_stats_snapshot`, `feature_analysis_draft`
- Model Validation domain
  - `model_experiment` (root)
  - `model_evaluation`, `model_threshold`, `model_validation_draft` (children / references)
- Forecast Explanation domain
  - `forecast_run` (root)
  - `forecast_point`, `forecast_actual`, `forecast_driver`, `forecast_explanation_draft` (children)

All child tables reference their root table with `ON DELETE CASCADE`.

## Entity Relationship Diagram (ERD)

Legend: `||` = exactly one, `o{` = zero or many.

```mermaid
%%{init: {"theme":"default","themeVariables":{"fontSize":"20px"}}}%%
flowchart LR
  subgraph CASE["Case/Fraud Investigation Domain"]
    FRAUD["fraud_case (root)"]
    ANOM["case_anomaly"]
    RULE["case_rule_hit"]
    TXN["case_transaction"]
    WF["case_workflow_field"]
    ACT["investigation_activity"]

    FRAUD -- "1 to 1\n(case_id)" --> ANOM
    FRAUD -- "1 to many\n(case_id)" --> RULE
    FRAUD -- "1 to many\n(case_id)" --> TXN
    FRAUD -- "1 to many\n(case_id)" --> WF
    FRAUD -- "1 to many\n(case_id)" --> ACT
  end

  subgraph OPS["Batch / Feature / Model Ops Domain"]
    BATCH["batch_execution (root)"]
    DQ["dq_rule_result"]
    BID["batch_incident_draft"]
    FDEF["feature_definition"]
    FSTAT["feature_stats_snapshot"]
    FDRAFT["feature_analysis_draft"]
    MEXP["model_experiment (root)"]
    MEVAL["model_evaluation"]
    MTH["model_threshold"]
    MDRAFT["model_validation_draft"]

    BATCH -- "1 to many\n(execution_id)" --> DQ
    BATCH -- "1 to 1\n(execution_id)" --> BID
    FDEF -- "1 to many\n(feature_name)" --> FSTAT
    MEXP -- "1 to many\n(experiment_id)" --> MEVAL
    MEXP -- "1 to 1\n(experiment_id)" --> MDRAFT
  end

  subgraph FORECAST["Forecast Explanation Domain"]
    RUN["forecast_run (root)"]
    POINT["forecast_point"]
    ACTUAL["forecast_actual"]
    DRIVER["forecast_driver"]
    DRAFT["forecast_explanation_draft"]

    RUN -- "1 to many\n(forecast_run_id)" --> POINT
    RUN -- "1 to many\n(forecast_run_id)" --> ACTUAL
    RUN -- "1 to many\n(forecast_run_id)" --> DRIVER
    RUN -- "1 to many\n(forecast_run_id)" --> DRAFT
  end
```

## Tables

### `fraud_case` (root)

**Primary key**
- `case_id`

**Columns**
- `case_id` `TEXT` NOT NULL
- `entity_id` `TEXT` NOT NULL
- `risk_tier` `TEXT` NOT NULL
- `batch_execution_id` `TEXT` NOT NULL
- `case_status` `TEXT` NOT NULL DEFAULT `'open'`
- `sla_due_at` `TEXT` NOT NULL
- `sla_tier` `TEXT` NOT NULL
- `evidence_status` `TEXT` NOT NULL DEFAULT `'missing'`
- `assigned_queue` `TEXT` NULL
- `fraud_score` `REAL` NOT NULL
- `anomaly_score` `REAL` NOT NULL
- `shap_velocity_24h` `REAL` NULL
- `shap_new_device` `REAL` NULL
- `shap_amount_zscore` `REAL` NULL
- `shap_geo_distance_km` `REAL` NULL
- `shap_merchant_category_mismatch` `REAL` NULL
- `baseline_txn_amount_daily_mean` `REAL` NULL
- `baseline_txn_amount_daily_std` `REAL` NULL
- `baseline_txn_count_daily_mean` `REAL` NULL
- `baseline_txn_count_daily_std` `REAL` NULL
- `peer_segment` `TEXT` NULL
- `peer_median_daily` `REAL` NULL
- `peer_p95_daily` `REAL` NULL
- `customer_first_name` `TEXT` NULL
- `customer_last_name` `TEXT` NULL
- `customer_email` `TEXT` NULL

**Check constraints**
- `risk_tier IN ('Tier1', 'Tier2', 'Tier3', 'Tier4')`
- `case_status IN ('open', 'in_progress', 'closed', 'escalated')`
- `sla_tier IN ('Tier1', 'Tier2', 'Tier3', 'Tier4')`
- `evidence_status IN ('complete', 'partial', 'missing')`
- `fraud_score >= 0.0 AND fraud_score <= 1.0`
- `anomaly_score >= 0.0 AND anomaly_score <= 1.0`
- `baseline_txn_amount_daily_std IS NULL OR baseline_txn_amount_daily_std >= 0.0`
- `baseline_txn_count_daily_std IS NULL OR baseline_txn_count_daily_std >= 0.0`

### `case_anomaly`

**Primary key**
- `case_id`

Note: PK on `case_id` makes this effectively 1:1 with `fraud_case` (at most one row per case).

**Foreign keys**
- `case_id -> fraud_case(case_id)` ON DELETE CASCADE

**Columns**
- `case_id` `TEXT` NOT NULL
- `alert_id` `TEXT` NOT NULL
- `feature` `TEXT` NOT NULL
- `observed_value` `REAL` NOT NULL
- `expected_min` `REAL` NULL
- `expected_max` `REAL` NULL

**Check constraints**
- `expected_min IS NULL OR expected_max IS NULL OR expected_min <= expected_max`

### `case_rule_hit`

**Primary key**
- `(case_id, rule_id)`

**Foreign keys**
- `case_id -> fraud_case(case_id)` ON DELETE CASCADE

**Columns**
- `case_id` `TEXT` NOT NULL
- `rule_id` `TEXT` NOT NULL
- `rule_name` `TEXT` NOT NULL
- `severity` `TEXT` NOT NULL
- `description` `TEXT` NULL

**Check constraints**
- `severity IN ('low', 'medium', 'high', 'critical')`

### `case_transaction`

**Primary key**
- `(case_id, txn_id)`

**Foreign keys**
- `case_id -> fraud_case(case_id)` ON DELETE CASCADE

**Columns**
- `case_id` `TEXT` NOT NULL
- `txn_id` `TEXT` NOT NULL
- `amount` `REAL` NOT NULL
- `channel` `TEXT` NOT NULL
- `device_id` `TEXT` NOT NULL
- `txn_ts` `TEXT` NOT NULL

**Check constraints**
- `amount >= 0.0`
- `channel IN ('mobile', 'web', 'branch', 'atm', 'api')`

### `case_workflow_field`

**Primary key**
- `(case_id, field_name)`

**Foreign keys**
- `case_id -> fraud_case(case_id)` ON DELETE CASCADE

**Columns**
- `case_id` `TEXT` NOT NULL
- `field_name` `TEXT` NOT NULL
- `field_value` `TEXT` NULL
- `field_value_type` `TEXT` NOT NULL DEFAULT `'string'`
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

**Check constraints**
- `field_value_type IN ('string', 'number', 'boolean', 'date', 'json', 'null')`

### `investigation_activity`

**Primary key**
- `activity_id`

**Foreign keys**
- `case_id -> fraud_case(case_id)` ON DELETE CASCADE

**Columns**
- `activity_id` `TEXT` NOT NULL
- `case_id` `TEXT` NOT NULL
- `actor_type` `TEXT` NOT NULL
- `actor_id` `TEXT` NULL
- `action` `TEXT` NOT NULL
- `payload_json` `TEXT` NULL
- `created_at` `TEXT` NOT NULL

**Check constraints**
- `actor_type IN ('workflow-agent', 'analyst', 'system')`

### `batch_execution` (root)

**Primary key**
- `execution_id`

**Columns**
- `execution_id` `TEXT` NOT NULL
- `pipeline_name` `TEXT` NOT NULL
- `status` `TEXT` NOT NULL
- `trigger_type` `TEXT` NOT NULL
- `started_at` `TEXT` NOT NULL
- `finished_at` `TEXT` NULL
- `failed_stage` `TEXT` NULL
- `records_processed` `INTEGER` NOT NULL DEFAULT `0`
- `records_failed` `INTEGER` NOT NULL DEFAULT `0`
- `hold_reason` `TEXT` NULL

**Check constraints**
- `status IN ('succeeded', 'failed', 'held')`

### `dq_rule_result`

**Primary key**
- `(execution_id, rule_id)`

**Foreign keys**
- `execution_id -> batch_execution(execution_id)` ON DELETE CASCADE

**Columns**
- `execution_id` `TEXT` NOT NULL
- `rule_id` `TEXT` NOT NULL
- `rule_name` `TEXT` NOT NULL
- `status` `TEXT` NOT NULL
- `severity` `TEXT` NOT NULL
- `dataset_name` `TEXT` NOT NULL
- `failed_records` `INTEGER` NOT NULL DEFAULT `0`
- `threshold_value` `REAL` NULL
- `observed_value` `REAL` NULL
- `message` `TEXT` NULL

**Check constraints**
- `status IN ('passed', 'failed', 'warn')`
- `severity IN ('low', 'medium', 'high', 'critical')`

### `batch_incident_draft`

**Primary key**
- `execution_id`

**Foreign keys**
- `execution_id -> batch_execution(execution_id)` ON DELETE CASCADE

**Columns**
- `execution_id` `TEXT` NOT NULL
- `draft_json` `TEXT` NOT NULL
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

### `feature_definition`

**Primary key**
- `feature_name`

**Columns**
- `feature_name` `TEXT` NOT NULL
- `description` `TEXT` NOT NULL
- `data_type` `TEXT` NOT NULL
- `source_table` `TEXT` NULL

### `feature_stats_snapshot`

**Primary key**
- `(feature_set, publication_id, snapshot_kind, feature_name)`

**Foreign keys**
- `feature_name -> feature_definition(feature_name)` ON DELETE CASCADE

**Columns**
- `feature_set` `TEXT` NOT NULL
- `publication_id` `TEXT` NOT NULL
- `snapshot_kind` `TEXT` NOT NULL
- `feature_name` `TEXT` NOT NULL
- `mean_val` `REAL` NULL
- `std_val` `REAL` NULL
- `null_rate` `REAL` NOT NULL
- `cardinality` `INTEGER` NOT NULL
- `min_val` `REAL` NULL
- `max_val` `REAL` NULL
- `sample_count` `INTEGER` NOT NULL
- `captured_at` `TEXT` NOT NULL

**Check constraints**
- `snapshot_kind IN ('baseline', 'current')`

### `feature_analysis_draft`

**Primary key**
- `(feature_set, publication_id)`

**Columns**
- `feature_set` `TEXT` NOT NULL
- `publication_id` `TEXT` NOT NULL
- `draft_json` `TEXT` NOT NULL
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

### `model_experiment` (root)

**Primary key**
- `experiment_id`

**Columns**
- `experiment_id` `TEXT` NOT NULL
- `model_version` `TEXT` NOT NULL
- `feature_set` `TEXT` NOT NULL
- `training_data_ref` `TEXT` NOT NULL
- `status` `TEXT` NOT NULL

**Check constraints**
- `status IN ('running', 'completed', 'failed')`

### `model_evaluation`

**Primary key**
- `(model_version, experiment_id, metric_set)`

**Foreign keys**
- `experiment_id -> model_experiment(experiment_id)` ON DELETE CASCADE

**Columns**
- `model_version` `TEXT` NOT NULL
- `experiment_id` `TEXT` NOT NULL
- `metric_set` `TEXT` NOT NULL
- `metrics_json` `TEXT` NOT NULL
- `evaluated_at` `TEXT` NOT NULL

**Check constraints**
- `metric_set IN ('train', 'validation', 'test', 'backtest')`

### `model_threshold`

**Primary key**
- `model_name`

**Columns**
- `model_name` `TEXT` NOT NULL
- `thresholds_json` `TEXT` NOT NULL
- `approved_by` `TEXT` NOT NULL
- `approved_at` `TEXT` NOT NULL

### `model_validation_draft`

**Primary key**
- `(model_version, experiment_id)`

**Foreign keys**
- `experiment_id -> model_experiment(experiment_id)` ON DELETE CASCADE

**Columns**
- `model_version` `TEXT` NOT NULL
- `experiment_id` `TEXT` NOT NULL
- `draft_json` `TEXT` NOT NULL
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

### `forecast_run` (root)

**Primary key**
- `forecast_run_id`

**Columns**
- `forecast_run_id` `TEXT` NOT NULL
- `batch_execution_id` `TEXT` NOT NULL
- `horizon` `TEXT` NOT NULL
- `metric` `TEXT` NOT NULL
- `unit` `TEXT` NOT NULL
- `produced_at` `TEXT` NOT NULL
- `status` `TEXT` NOT NULL DEFAULT `'produced'`

**Check constraints**
- `horizon IN ('daily', 'monthly')`
- `status IN ('produced', 'reconciled', 'archived')`

### `forecast_point`

**Primary key**
- `(forecast_run_id, period)`

**Foreign keys**
- `forecast_run_id -> forecast_run(forecast_run_id)` ON DELETE CASCADE

**Columns**
- `forecast_run_id` `TEXT` NOT NULL
- `period` `TEXT` NOT NULL
- `forecast_value` `REAL` NOT NULL

### `forecast_actual`

**Primary key**
- `(forecast_run_id, period)`

**Foreign keys**
- `forecast_run_id -> forecast_run(forecast_run_id)` ON DELETE CASCADE

**Columns**
- `forecast_run_id` `TEXT` NOT NULL
- `period` `TEXT` NOT NULL
- `actual_value` `REAL` NOT NULL
- `reconciliation_status` `TEXT` NOT NULL DEFAULT `'pending'`
- `reconciled_at` `TEXT` NULL

**Check constraints**
- `reconciliation_status IN ('reconciled', 'partial', 'pending')`

### `forecast_driver`

**Primary key**
- `(forecast_run_id, driver_id)`

**Foreign keys**
- `forecast_run_id -> forecast_run(forecast_run_id)` ON DELETE CASCADE

**Columns**
- `forecast_run_id` `TEXT` NOT NULL
- `driver_id` `TEXT` NOT NULL
- `driver_name` `TEXT` NOT NULL
- `attributed_variance` `REAL` NOT NULL
- `attribution_pct` `REAL` NULL
- `rank` `INTEGER` NOT NULL

### `forecast_explanation_draft`

**Primary key**
- `(forecast_run_id, horizon)`

**Foreign keys**
- `forecast_run_id -> forecast_run(forecast_run_id)` ON DELETE CASCADE

**Columns**
- `forecast_run_id` `TEXT` NOT NULL
- `horizon` `TEXT` NOT NULL
- `draft_json` `TEXT` NOT NULL
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

**Check constraints**
- `horizon IN ('daily', 'monthly')`

### `report_narrative_draft`

**Primary key**
- `report_id` (format: `{forecast_run_id}:{horizon}` for forecasting reports)

**Columns**
- `report_id` `TEXT` NOT NULL
- `draft_json` `TEXT` NOT NULL
- `updated_at` `TEXT` NOT NULL
- `updated_by` `TEXT` NOT NULL

Reporting narratives are sourced from finalized forecast datasets via `ReportRepository` (no separate report staging tables in MVP).

## Relationship Matrix

- `fraud_case (1) -> (0..1) case_anomaly` via `case_id`
- `fraud_case (1) -> (0..N) case_rule_hit` via `case_id`
- `fraud_case (1) -> (0..N) case_transaction` via `case_id`
- `fraud_case (1) -> (0..N) case_workflow_field` via `case_id`
- `fraud_case (1) -> (0..N) investigation_activity` via `case_id`
- `forecast_run (1) -> (0..N) forecast_point` via `forecast_run_id`
- `forecast_run (1) -> (0..N) forecast_actual` via `forecast_run_id`
- `forecast_run (1) -> (0..N) forecast_driver` via `forecast_run_id`
- `forecast_run (1) -> (0..N) forecast_explanation_draft` via `forecast_run_id` (unique per horizon)

All relationships use `ON DELETE CASCADE`.
