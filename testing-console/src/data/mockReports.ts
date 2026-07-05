import type { ReportDetail } from '@/types'

export const mockReports: ReportDetail[] = [
  {
    report_id: 'forecast_run_daily_003:daily',
    forecast_run_id: 'forecast_run_daily_003',
    horizon: 'daily',
    title: 'Daily Transaction Volume Report',
    status: 'draft_ready',
    produced_at: '2026-07-03T08:35:00Z',
    metrics: [
      { metric_id: 'variance', label: 'Forecast vs Actual', value: '+13.9%', change_pct: 13.9 },
      { metric_id: 'mae', label: 'MAE (txn count)', value: '973' },
      { metric_id: 'drift', label: 'Drift Detected', value: 'Yes', change_pct: 7.4 },
      { metric_id: 'top_driver', label: 'Top Driver', value: 'deferred_web_volume' },
    ],
    narrative:
      'Daily transaction volume exceeded forecast by 13.9% on 2026-07-03. The largest drivers were deferred web volume released after the ops recovery window and a holiday-week velocity spike. The same July 3 lineage that triggered the Batch/Model Readiness review appears in the reporting narrative, and drift detection flagged a 7.4% deviation from the trailing baseline.',
    sources: ['forecast_run_daily_003', 'reconciled_actuals', 'ops_recovery_log', 'driver_attribution_table'],
    key_movements: [
      { label: 'Deferred Web Volume', direction: 'up', impact: '+6.6%' },
      { label: 'Holiday Velocity', direction: 'up', impact: '+4.6%' },
      { label: 'Backlog Release', direction: 'up', impact: '+2.7%' },
    ],
  },
  {
    report_id: 'forecast_run_monthly_001:monthly',
    forecast_run_id: 'forecast_run_monthly_001',
    horizon: 'monthly',
    title: 'Monthly Revenue Forecast Report',
    status: 'pending_review',
    produced_at: '2025-06-01T06:00:00Z',
    metrics: [
      { metric_id: 'variance', label: 'Forecast vs Actual', value: '-3.2%', change_pct: -3.2 },
      { metric_id: 'mae', label: 'MAE', value: '$42.5K' },
      { metric_id: 'seasonality', label: 'Seasonality Impact', value: '+5.1%', change_pct: 5.1 },
      { metric_id: 'top_driver', label: 'Top Driver', value: 'mid_week_seasonality' },
    ],
    narrative:
      'Monthly revenue tracked 3.2% below forecast for the reporting period. Mid-week seasonality was the primary negative driver, partially offset by mobile channel volume growth. No material drift detected across the monthly horizon.',
    sources: ['forecast_run_monthly_001', 'monthly_actuals', 'seasonality_index'],
    key_movements: [
      { label: 'Seasonality', direction: 'down', impact: '-5.1%' },
      { label: 'Mobile Channel', direction: 'up', impact: '+2.8%' },
    ],
  },
]

export function getMockReport(reportId: string): ReportDetail | undefined {
  return mockReports.find((r) => r.report_id === reportId)
}
