import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Zap } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label, Textarea } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Chip } from '@/components/ui/Chip'
import type { TriggerType } from '@/types'

const triggers: { value: TriggerType; label: string; lab: string }[] = [
  { value: 'dq_batch_failure', label: 'DQ Batch Failure', lab: '/labs/operations/batch' },
  { value: 'feature_store_published', label: 'Feature Store Published', lab: '/labs/operations/features' },
  { value: 'feature_drift_breach', label: 'Feature Drift Breach', lab: '/labs/operations/features' },
  { value: 'candidate_model_evaluated', label: 'Candidate Model Evaluated', lab: '/labs/operations/validation' },
  { value: 'fraud_risk_case_created', label: 'Fraud Risk Case Created', lab: '/labs/case-investigation' },
  { value: 'anomaly_alert_created', label: 'Anomaly Alert Created', lab: '/labs/case-investigation' },
  { value: 'fraud_anomaly_combined', label: 'Fraud + Anomaly Combined', lab: '/labs/case-investigation' },
  { value: 'forecast_produced', label: 'Forecast Produced', lab: '/labs/forecast' },
  { value: 'case_adjudicated', label: 'Case Adjudicated', lab: '/labs/communication' },
  { value: 'customer_contact_required', label: 'Customer Contact Required', lab: '/labs/communication' },
]

const defaultPayloads: Record<TriggerType, string> = {
  dq_batch_failure: JSON.stringify({ execution_id: 'batch_2026-07-03' }, null, 2),
  feature_store_published: JSON.stringify({ feature_set: 'payment_risk_v4', publication_id: 'pub_2026_07_03' }, null, 2),
  feature_drift_breach: JSON.stringify({ feature_set: 'payment_risk_v4', publication_id: 'pub_2026_07_03', breached_features: ['new_device_ratio', 'txn_velocity_24h'] }, null, 2),
  candidate_model_evaluated: JSON.stringify({ model_version: 'payment_fraud_v4.3', experiment_id: 'exp_payment_fraud_v4_3' }, null, 2),
  fraud_risk_case_created: JSON.stringify({ case_id: 'case_001', fraud_score: 0.91 }, null, 2),
  anomaly_alert_created: JSON.stringify({ case_id: 'case_002', anomaly_score: 0.55 }, null, 2),
  fraud_anomaly_combined: JSON.stringify({ case_id: 'case_001', fraud_score: 0.91, anomaly_score: 0.78 }, null, 2),
  forecast_produced: JSON.stringify({ forecast_run_id: 'forecast_run_daily_003', horizon: 'daily' }, null, 2),
  case_adjudicated: JSON.stringify({ case_id: 'case_001', outcome: 'approved' }, null, 2),
  customer_contact_required: JSON.stringify({ case_id: 'case_001', template_id: 'payment_delay_notice' }, null, 2),
}

export function EventSimulatorPage() {
  const navigate = useNavigate()
  const [trigger, setTrigger] = useState<TriggerType>('fraud_anomaly_combined')
  const [payload, setPayload] = useState(defaultPayloads.fraud_anomaly_combined)

  function handleTriggerChange(value: TriggerType) {
    setTrigger(value)
    setPayload(defaultPayloads[value])
  }

  function handleDispatch() {
    const config = triggers.find((t) => t.value === trigger)
    if (config) {
      navigate(config.lab, { state: { simulatedPayload: JSON.parse(payload) } })
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Event Simulator</h1>
        <p className="text-sm text-muted-foreground">Build and dispatch synthetic trigger events to agent labs</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-base">Trigger Configuration</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Event Trigger</Label>
              <Select value={trigger} onValueChange={(v) => handleTriggerChange(v as TriggerType)}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {triggers.map((t) => (
                    <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Event Payload (JSON)</Label>
              <Textarea className="min-h-[200px] font-mono text-xs" value={payload} onChange={(e) => setPayload(e.target.value)} />
            </div>

            <div className="flex flex-wrap gap-1.5">
              <Chip label="case_001" variant="evidence" onClick={() => setPayload(defaultPayloads.fraud_anomaly_combined)} />
              <Chip label="case_002" variant="evidence" onClick={() => setPayload(defaultPayloads.anomaly_alert_created)} />
              <Chip label="forecast_run" variant="source" onClick={() => { setTrigger('forecast_produced'); setPayload(defaultPayloads.forecast_produced) }} />
            </div>

            <Button className="w-full" onClick={handleDispatch}>
              <Zap className="h-4 w-4" />
              Dispatch to Lab
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="text-base">Routing Preview</CardTitle></CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p><span className="text-muted-foreground">Trigger:</span> {trigger.replace(/_/g, ' ')}</p>
            <p><span className="text-muted-foreground">Target lab:</span> {triggers.find((t) => t.value === trigger)?.lab}</p>
            <p className="text-xs text-muted-foreground">
              The simulator navigates to the appropriate lab with the payload. Run the flow from the lab to execute agents.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
