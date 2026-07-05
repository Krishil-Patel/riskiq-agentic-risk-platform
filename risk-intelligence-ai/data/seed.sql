INSERT OR REPLACE INTO batch_execution (
  execution_id, pipeline_name, status, trigger_type, started_at, finished_at,
  failed_stage, records_processed, records_failed, hold_reason
) VALUES (
  'batch_2025-06-18', 'daily_feature_and_scoring', 'failed', 'scheduler',
  '2025-06-18T05:45:00Z', '2025-06-18T05:52:00Z',
  'dq_validation', 245000, 1580, 'Downstream scoring cycle held due to failed DQ controls'
);

INSERT OR REPLACE INTO dq_rule_result (
  execution_id, rule_id, rule_name, status, severity, dataset_name,
  failed_records, threshold_value, observed_value, message
) VALUES
  ('batch_2025-06-18', 'DQ-001', 'null_rate_payment_amount', 'failed', 'critical', 'transactions_curated', 1250, 0.02, 0.081, 'Null rate exceeded threshold after upstream enrichment'),
  ('batch_2025-06-18', 'DQ-002', 'duplicate_txn_id', 'failed', 'high', 'transactions_curated', 280, 0.0, 280.0, 'Duplicate transaction identifiers detected in the curated layer'),
  ('batch_2025-06-18', 'DQ-003', 'customer_key_coverage', 'failed', 'medium', 'customer_features', 50, 0.995, 0.973, 'Customer key coverage dropped below minimum threshold');

INSERT OR REPLACE INTO feature_definition (
  feature_name, description, data_type, source_table
) VALUES
  ('txn_velocity_24h', 'Count of customer transactions in the trailing 24 hour window.', 'float', 'customer_features'),
  ('new_device_ratio', 'Share of recent transactions initiated from unseen devices.', 'float', 'device_features'),
  ('merchant_category_entropy', 'Entropy of merchant categories across recent payment activity.', 'float', 'merchant_features');

INSERT OR REPLACE INTO feature_stats_snapshot (
  feature_set, publication_id, snapshot_kind, feature_name, mean_val, std_val,
  null_rate, cardinality, min_val, max_val, sample_count, captured_at
) VALUES
  ('payment_risk_v3', 'baseline', 'baseline', 'txn_velocity_24h', 2.4, 0.8, 0.010, 1200, 0.0, 9.0, 250000, '2025-06-10T05:00:00Z'),
  ('payment_risk_v3', 'baseline', 'baseline', 'new_device_ratio', 0.08, 0.03, 0.005, 400, 0.0, 1.0, 250000, '2025-06-10T05:00:00Z'),
  ('payment_risk_v3', 'baseline', 'baseline', 'merchant_category_entropy', 1.3, 0.2, 0.002, 150, 0.1, 2.8, 250000, '2025-06-10T05:00:00Z'),
  ('payment_risk_v3', 'pub_2025_06_18', 'current', 'txn_velocity_24h', 3.1, 0.9, 0.042, 1320, 0.0, 12.0, 245000, '2025-06-18T05:35:00Z'),
  ('payment_risk_v3', 'pub_2025_06_18', 'current', 'new_device_ratio', 0.16, 0.05, 0.061, 610, 0.0, 1.0, 245000, '2025-06-18T05:35:00Z'),
  ('payment_risk_v3', 'pub_2025_06_18', 'current', 'merchant_category_entropy', 1.5, 0.3, 0.004, 220, 0.1, 3.4, 245000, '2025-06-18T05:35:00Z');

INSERT OR REPLACE INTO model_experiment (
  experiment_id, model_version, feature_set, training_data_ref, status
) VALUES (
  'exp_payment_fraud_v4_2', 'payment_fraud_v4.2', 'payment_risk_v3', 'train_snapshot_2025_06_18', 'completed'
);

INSERT OR REPLACE INTO model_evaluation (
  model_version, experiment_id, metric_set, metrics_json, evaluated_at
) VALUES
  ('payment_fraud_v4.2', 'exp_payment_fraud_v4_2', 'train', '{"auc": 0.951, "ks": 0.521, "psi": 0.041, "precision_at_5": 0.44}', '2025-06-18T09:10:00Z'),
  ('payment_fraud_v4.2', 'exp_payment_fraud_v4_2', 'validation', '{"auc": 0.901, "ks": 0.432, "psi": 0.072, "precision_at_5": 0.39}', '2025-06-18T09:10:00Z'),
  ('payment_fraud_v4.2', 'exp_payment_fraud_v4_2', 'test', '{"auc": 0.882, "ks": 0.401, "psi": 0.116, "precision_at_5": 0.34}', '2025-06-18T09:10:00Z'),
  ('payment_fraud_v4.2', 'exp_payment_fraud_v4_2', 'backtest', '{"auc": 0.874, "ks": 0.394, "psi": 0.121, "precision_at_5": 0.32}', '2025-06-18T09:10:00Z');

INSERT OR REPLACE INTO model_threshold (
  model_name, thresholds_json, approved_by, approved_at
) VALUES (
  'payment_fraud', '{"auc_min": 0.89, "ks_min": 0.40, "psi_max": 0.10, "precision_at_5_min": 0.35}',
  'model-risk-committee', '2025-06-01T12:00:00Z'
);

INSERT OR REPLACE INTO batch_execution (
  execution_id, pipeline_name, status, trigger_type, started_at, finished_at,
  failed_stage, records_processed, records_failed, hold_reason
) VALUES (
  'batch_2026-07-03', 'daily_feature_and_scoring', 'failed', 'scheduler',
  '2026-07-03T05:40:00Z', '2026-07-03T05:48:00Z',
  'dq_validation', 268400, 2150, 'Downstream scoring publish held after enrichment schema drift breached DQ controls'
);

INSERT OR REPLACE INTO dq_rule_result (
  execution_id, rule_id, rule_name, status, severity, dataset_name,
  failed_records, threshold_value, observed_value, message
) VALUES
  ('batch_2026-07-03', 'DQ-101', 'null_rate_payment_amount', 'failed', 'critical', 'transactions_curated', 1680, 0.02, 0.094, 'Null rate exceeded threshold after upstream enrichment schema drift'),
  ('batch_2026-07-03', 'DQ-204', 'duplicate_customer_event_id', 'failed', 'high', 'transactions_curated', 390, 0.0, 390.0, 'Duplicate event identifiers detected in the curated layer'),
  ('batch_2026-07-03', 'DQ-330', 'customer_key_coverage', 'failed', 'medium', 'customer_features', 80, 0.995, 0.971, 'Customer feature coverage dropped below minimum threshold after late join-key changes');

INSERT OR REPLACE INTO feature_stats_snapshot (
  feature_set, publication_id, snapshot_kind, feature_name, mean_val, std_val,
  null_rate, cardinality, min_val, max_val, sample_count, captured_at
) VALUES
  ('payment_risk_v4', 'baseline', 'baseline', 'txn_velocity_24h', 2.6, 0.8, 0.011, 1240, 0.0, 9.8, 255000, '2026-06-24T05:00:00Z'),
  ('payment_risk_v4', 'baseline', 'baseline', 'new_device_ratio', 0.09, 0.03, 0.006, 420, 0.0, 1.0, 255000, '2026-06-24T05:00:00Z'),
  ('payment_risk_v4', 'baseline', 'baseline', 'merchant_category_entropy', 1.35, 0.21, 0.002, 162, 0.1, 2.9, 255000, '2026-06-24T05:00:00Z'),
  ('payment_risk_v4', 'pub_2026_07_03', 'current', 'txn_velocity_24h', 3.42, 0.97, 0.045, 1390, 0.0, 13.1, 268400, '2026-07-03T06:05:00Z'),
  ('payment_risk_v4', 'pub_2026_07_03', 'current', 'new_device_ratio', 0.19, 0.06, 0.064, 690, 0.0, 1.0, 268400, '2026-07-03T06:05:00Z'),
  ('payment_risk_v4', 'pub_2026_07_03', 'current', 'merchant_category_entropy', 1.58, 0.31, 0.004, 238, 0.1, 3.6, 268400, '2026-07-03T06:05:00Z');

INSERT OR REPLACE INTO model_experiment (
  experiment_id, model_version, feature_set, training_data_ref, status
) VALUES (
  'exp_payment_fraud_v4_3', 'payment_fraud_v4.3', 'payment_risk_v4', 'train_snapshot_2026_07_03', 'completed'
);

INSERT OR REPLACE INTO model_evaluation (
  model_version, experiment_id, metric_set, metrics_json, evaluated_at
) VALUES
  ('payment_fraud_v4.3', 'exp_payment_fraud_v4_3', 'train', '{"auc": 0.956, "ks": 0.533, "psi": 0.052, "precision_at_5": 0.46}', '2026-07-03T09:20:00Z'),
  ('payment_fraud_v4.3', 'exp_payment_fraud_v4_3', 'validation', '{"auc": 0.908, "ks": 0.438, "psi": 0.081, "precision_at_5": 0.40}', '2026-07-03T09:20:00Z'),
  ('payment_fraud_v4.3', 'exp_payment_fraud_v4_3', 'test', '{"auc": 0.887, "ks": 0.407, "psi": 0.112, "precision_at_5": 0.36}', '2026-07-03T09:20:00Z'),
  ('payment_fraud_v4.3', 'exp_payment_fraud_v4_3', 'backtest', '{"auc": 0.878, "ks": 0.398, "psi": 0.119, "precision_at_5": 0.33}', '2026-07-03T09:20:00Z');

-- case_001
INSERT OR REPLACE INTO fraud_case (
  case_id, entity_id, risk_tier, batch_execution_id, case_status,
  sla_due_at, sla_tier, evidence_status, assigned_queue,
  fraud_score, anomaly_score,
  shap_velocity_24h, shap_new_device, shap_amount_zscore, shap_geo_distance_km, shap_merchant_category_mismatch,
  baseline_txn_amount_daily_mean, baseline_txn_amount_daily_std,
  baseline_txn_count_daily_mean, baseline_txn_count_daily_std,
  peer_segment, peer_median_daily, peer_p95_daily,
  customer_first_name, customer_last_name, customer_email
) VALUES (
  'case_001', 'cust_8821', 'Tier3', 'batch_2025-06-18', 'open',
  '2025-06-19T14:00:00Z', 'Tier3', 'missing', NULL,
  0.91, 0.78,
  0.34, 0.28, 0.19, 0.12, NULL,
  420.0, 95.0, 2.1, 0.8,
  'retail_mobile', 380.0, 720.0,
  'Jordan', 'Miller', 'jordan.miller@example.com'
);

INSERT OR REPLACE INTO case_rule_hit (case_id, rule_id, rule_name, severity, description) VALUES
  ('case_001', 'R-0142', 'velocity_24h', 'high', 'More than 5 transactions in 24 hours'),
  ('case_001', 'R-0089', 'new_device_high_amount', 'medium', 'High-value transaction from unseen device');

INSERT OR REPLACE INTO case_transaction (case_id, txn_id, amount, channel, device_id, txn_ts) VALUES
  ('case_001', 'txn_100', 120.0, 'mobile', 'dev_known_01', '2025-06-17T10:00:00Z'),
  ('case_001', 'txn_101', 85.5, 'mobile', 'dev_known_01', '2025-06-17T14:30:00Z'),
  ('case_001', 'txn_102', 9840.0, 'web', 'dev_new_99', '2025-06-18T09:15:00Z');

INSERT OR REPLACE INTO case_anomaly (case_id, alert_id, feature, observed_value, expected_min, expected_max) VALUES
  ('case_001', 'anom_441', 'txn_amount_daily', 9840.0, 200.0, 800.0);

-- case_002
INSERT OR REPLACE INTO fraud_case (
  case_id, entity_id, risk_tier, batch_execution_id, case_status,
  sla_due_at, sla_tier, evidence_status, assigned_queue,
  fraud_score, anomaly_score,
  shap_velocity_24h, shap_new_device, shap_amount_zscore, shap_geo_distance_km, shap_merchant_category_mismatch,
  baseline_txn_amount_daily_mean, baseline_txn_amount_daily_std,
  baseline_txn_count_daily_mean, baseline_txn_count_daily_std,
  peer_segment, peer_median_daily, peer_p95_daily,
  customer_first_name, customer_last_name, customer_email
) VALUES (
  'case_002', 'cust_4410', 'Tier2', 'batch_2025-06-18', 'open',
  '2027-06-19T14:00:00Z', 'Tier2', 'missing', NULL,
  0.62, 0.55,
  NULL, NULL, 0.15, 0.08, 0.22,
  120.0, 40.0, NULL, NULL,
  'retail_web', 110.0, 210.0,
  'Sam', 'Chen', 'sam.chen@example.com'
);

INSERT OR REPLACE INTO case_rule_hit (case_id, rule_id, rule_name, severity, description) VALUES
  ('case_002', 'R-0201', 'unusual_merchant_category', 'medium', 'Merchant category differs from customer profile');

INSERT OR REPLACE INTO case_transaction (case_id, txn_id, amount, channel, device_id, txn_ts) VALUES
  ('case_002', 'txn_200', 45.0, 'mobile', 'dev_known_02', '2025-06-17T08:00:00Z'),
  ('case_002', 'txn_201', 320.0, 'web', 'dev_known_02', '2025-06-18T11:00:00Z');

INSERT OR REPLACE INTO case_anomaly (case_id, alert_id, feature, observed_value, expected_min, expected_max) VALUES
  ('case_002', 'anom_220', 'txn_amount_daily', 320.0, 50.0, 250.0);

-- forecast_run_daily_001 — on-track week
INSERT OR REPLACE INTO forecast_run (
  forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
) VALUES (
  'forecast_run_daily_001', 'batch_2025-06-18', 'daily', 'txn_count', 'count',
  '2025-06-18T06:00:00Z', 'reconciled'
);

INSERT OR REPLACE INTO forecast_point (forecast_run_id, period, forecast_value) VALUES
  ('forecast_run_daily_001', '2025-06-16', 11800),
  ('forecast_run_daily_001', '2025-06-17', 12000),
  ('forecast_run_daily_001', '2025-06-18', 12100);

INSERT OR REPLACE INTO forecast_actual (
  forecast_run_id, period, actual_value, reconciliation_status, reconciled_at
) VALUES
  ('forecast_run_daily_001', '2025-06-16', 11750, 'reconciled', '2025-06-17T01:00:00Z'),
  ('forecast_run_daily_001', '2025-06-17', 11920, 'reconciled', '2025-06-18T01:00:00Z'),
  ('forecast_run_daily_001', '2025-06-18', 12050, 'reconciled', '2025-06-19T01:00:00Z');

INSERT OR REPLACE INTO forecast_driver (
  forecast_run_id, driver_id, driver_name, attributed_variance, attribution_pct, rank
) VALUES
  ('forecast_run_daily_001', 'drv_seasonality', 'mid_week_seasonality', -30, 0.35, 1),
  ('forecast_run_daily_001', 'drv_mobile_channel', 'mobile_channel_volume', 20, 0.25, 2);

-- forecast_run_daily_002 — large miss on 2025-06-18
INSERT OR REPLACE INTO forecast_run (
  forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
) VALUES (
  'forecast_run_daily_002', 'batch_2025-06-18', 'daily', 'txn_count', 'count',
  '2025-06-18T06:00:00Z', 'reconciled'
);

INSERT OR REPLACE INTO forecast_point (forecast_run_id, period, forecast_value) VALUES
  ('forecast_run_daily_002', '2025-06-16', 11800),
  ('forecast_run_daily_002', '2025-06-17', 12100),
  ('forecast_run_daily_002', '2025-06-18', 12400);

INSERT OR REPLACE INTO forecast_actual (
  forecast_run_id, period, actual_value, reconciliation_status, reconciled_at
) VALUES
  ('forecast_run_daily_002', '2025-06-16', 11750, 'reconciled', '2025-06-17T01:00:00Z'),
  ('forecast_run_daily_002', '2025-06-17', 11900, 'reconciled', '2025-06-18T01:00:00Z'),
  ('forecast_run_daily_002', '2025-06-18', 9840, 'reconciled', '2025-06-19T01:00:00Z');

INSERT OR REPLACE INTO forecast_driver (
  forecast_run_id, driver_id, driver_name, attributed_variance, attribution_pct, rank
) VALUES
  ('forecast_run_daily_002', 'drv_web_channel', 'web_channel_surge', -1800, 0.55, 1),
  ('forecast_run_daily_002', 'drv_seasonality', 'mid_week_seasonality', -400, 0.25, 2),
  ('forecast_run_daily_002', 'drv_fraud_blocks', 'fraud_block_volume', -360, 0.20, 3);

-- forecast_run_daily_003 — July 3 recovery window overshoot
INSERT OR REPLACE INTO forecast_run (
  forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
) VALUES (
  'forecast_run_daily_003', 'batch_2026-07-03', 'daily', 'txn_count', 'count',
  '2026-07-03T06:10:00Z', 'reconciled'
);

INSERT OR REPLACE INTO forecast_point (forecast_run_id, period, forecast_value) VALUES
  ('forecast_run_daily_003', '2026-07-01', 12450),
  ('forecast_run_daily_003', '2026-07-02', 12620),
  ('forecast_run_daily_003', '2026-07-03', 12800);

INSERT OR REPLACE INTO forecast_actual (
  forecast_run_id, period, actual_value, reconciliation_status, reconciled_at
) VALUES
  ('forecast_run_daily_003', '2026-07-01', 12320, 'reconciled', '2026-07-02T01:00:00Z'),
  ('forecast_run_daily_003', '2026-07-02', 12540, 'reconciled', '2026-07-03T01:00:00Z'),
  ('forecast_run_daily_003', '2026-07-03', 14580, 'reconciled', '2026-07-04T01:00:00Z');

INSERT OR REPLACE INTO forecast_driver (
  forecast_run_id, driver_id, driver_name, attributed_variance, attribution_pct, rank
) VALUES
  ('forecast_run_daily_003', 'drv_web_deferred', 'deferred_web_volume', 1120, 0.47, 1),
  ('forecast_run_daily_003', 'drv_holiday', 'holiday_week_velocity', 780, 0.33, 2),
  ('forecast_run_daily_003', 'drv_manual_recovery', 'post_recovery_backlog_release', 480, 0.20, 3);

-- forecast_run_monthly_001 — seasonal dip
INSERT OR REPLACE INTO forecast_run (
  forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
) VALUES (
  'forecast_run_monthly_001', 'batch_2025-06-18', 'monthly', 'txn_count', 'count',
  '2025-06-30T06:00:00Z', 'reconciled'
);

INSERT OR REPLACE INTO forecast_point (forecast_run_id, period, forecast_value) VALUES
  ('forecast_run_monthly_001', '2025-04', 350000),
  ('forecast_run_monthly_001', '2025-05', 365000),
  ('forecast_run_monthly_001', '2025-06', 380000);

INSERT OR REPLACE INTO forecast_actual (
  forecast_run_id, period, actual_value, reconciliation_status, reconciled_at
) VALUES
  ('forecast_run_monthly_001', '2025-04', 348500, 'reconciled', '2025-05-02T01:00:00Z'),
  ('forecast_run_monthly_001', '2025-05', 361200, 'reconciled', '2025-06-02T01:00:00Z'),
  ('forecast_run_monthly_001', '2025-06', 352800, 'reconciled', '2025-07-02T01:00:00Z');

INSERT OR REPLACE INTO forecast_driver (
  forecast_run_id, driver_id, driver_name, attributed_variance, attribution_pct, rank
) VALUES
  ('forecast_run_monthly_001', 'drv_seasonality', 'summer_seasonality_dip', -22000, 0.62, 1),
  ('forecast_run_monthly_001', 'drv_promo', 'promo_campaign_lift', 5200, 0.38, 2);
