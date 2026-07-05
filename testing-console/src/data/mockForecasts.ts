import type { ForecastDetail } from '@/types'

export const mockForecasts: ForecastDetail[] = [
  {
    forecast_run_id: 'forecast_run_daily_001',
    batch_execution_id: 'batch_2025-06-18',
    horizon: 'daily',
    metric: 'txn_count',
    unit: 'count',
    produced_at: '2025-06-18T06:00:00Z',
    status: 'reconciled',
    forecast_points: [
      { period: '2025-06-16', forecast_value: 11800, actual_value: 11750 },
      { period: '2025-06-17', forecast_value: 12000, actual_value: 11920 },
      { period: '2025-06-18', forecast_value: 12100, actual_value: 12050 },
    ],
    actuals: [
      { period: '2025-06-16', actual_value: 11750, reconciliation_status: 'reconciled' },
      { period: '2025-06-17', actual_value: 11920, reconciliation_status: 'reconciled' },
      { period: '2025-06-18', actual_value: 12050, reconciliation_status: 'reconciled' },
    ],
    drivers: [
      { driver_id: 'drv_seasonality', driver_name: 'mid_week_seasonality', attributed_variance: -30, attribution_pct: 0.35, rank: 1 },
      { driver_id: 'drv_mobile_channel', driver_name: 'mobile_channel_volume', attributed_variance: 20, attribution_pct: 0.25, rank: 2 },
    ],
    variance_pct: 2.1,
    mae: 42.5,
    top_driver: 'mid_week_seasonality',
    drift_detected: false,
    narrative:
      'Forecast tracked closely with actuals across the three-day window. Minor negative variance on 2025-06-16 is primarily attributed to mid-week seasonality. Mobile channel volume provided a partial offset on 2025-06-18. No material drift detected.',
    sources: ['forecast_run_daily_001', 'reconciled_actuals', 'driver_attribution_table'],
  },
  {
    forecast_run_id: 'forecast_run_daily_003',
    batch_execution_id: 'batch_2026-07-03',
    horizon: 'daily',
    metric: 'txn_count',
    unit: 'count',
    produced_at: '2026-07-03T06:10:00Z',
    status: 'reconciled',
    forecast_points: [
      { period: '2026-07-01', forecast_value: 12450, actual_value: 12320 },
      { period: '2026-07-02', forecast_value: 12620, actual_value: 12540 },
      { period: '2026-07-03', forecast_value: 12800, actual_value: 14580 },
    ],
    actuals: [
      { period: '2026-07-01', actual_value: 12320, reconciliation_status: 'reconciled' },
      { period: '2026-07-02', actual_value: 12540, reconciliation_status: 'reconciled' },
      { period: '2026-07-03', actual_value: 14580, reconciliation_status: 'reconciled' },
    ],
    drivers: [
      { driver_id: 'drv_web_deferred', driver_name: 'deferred_web_volume', attributed_variance: 1120, attribution_pct: 0.47, rank: 1 },
      { driver_id: 'drv_holiday', driver_name: 'holiday_week_velocity', attributed_variance: 780, attribution_pct: 0.33, rank: 2 },
      { driver_id: 'drv_manual_recovery', driver_name: 'post_recovery_backlog_release', attributed_variance: 480, attribution_pct: 0.20, rank: 3 },
    ],
    variance_pct: 13.9,
    /** Mean absolute error in same units as `metric` / `unit` (txn count here) */
    mae: 973.3,
    top_driver: 'deferred_web_volume',
    drift_detected: true,
    narrative:
      'Actual daily transaction volume exceeded forecast by 13.9% on 2026-07-03 after the repaired pipeline released deferred web traffic and holiday-week velocity spiked above baseline. Drift is present and should be called out in reporting.',
    sources: ['forecast_run_daily_003', 'reconciled_actuals', 'ops_recovery_log', 'driver_attribution_table'],
  },
  {
    forecast_run_id: 'forecast_run_monthly_001',
    batch_execution_id: 'batch_2025-06-18',
    horizon: 'monthly',
    metric: 'txn_count',
    unit: 'count',
    produced_at: '2025-06-18T06:00:00Z',
    status: 'reconciled',
    forecast_points: [
      { period: '2025-04', forecast_value: 350000, actual_value: 348500 },
      { period: '2025-05', forecast_value: 365000, actual_value: 361200 },
      { period: '2025-06', forecast_value: 380000, actual_value: 352800 },
    ],
    actuals: [
      { period: '2025-04', actual_value: 348500, reconciliation_status: 'reconciled' },
      { period: '2025-05', actual_value: 361200, reconciliation_status: 'reconciled' },
      { period: '2025-06', actual_value: 352800, reconciliation_status: 'reconciled' },
    ],
    drivers: [
      { driver_id: 'drv_seasonality', driver_name: 'summer_seasonality_dip', attributed_variance: -22000, attribution_pct: 0.62, rank: 1 },
      { driver_id: 'drv_promo', driver_name: 'promo_campaign_lift', attributed_variance: 5200, attribution_pct: 0.38, rank: 2 },
    ],
    variance_pct: -7.2,
    mae: 8200,
    top_driver: 'summer_seasonality_dip',
    drift_detected: true,
    narrative: 'June undershot forecast due to summer seasonality dip, partially offset by promo campaign lift.',
    sources: ['forecast_run_monthly_001', 'reconciled_actuals', 'driver_attribution_table'],
  },
]
