import { Play, ArrowRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Chip } from '@/components/ui/Chip'
import { Label } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { CodeBlock } from '@/components/ui/JsonViewer'
import { ScenarioPicker } from '@/components/flow/ScenarioPicker'
import { getCasePayload, evidenceChips } from '@/data/mockCases'
import type { CaseScenario } from '@/data/scenarios'
import { useState } from 'react'
import type { TriggerType } from '@/types'

interface InputTriggerPanelProps {
  selectedId: string | null
  onSelect: (scenario: import('@/data/scenarios').Scenario) => void
  onRun: () => void
  runDisabled: boolean
  running: boolean
  scenario: CaseScenario | null
}

const TRIGGER_LABELS: Record<TriggerType, string> = {
  fraud_anomaly_combined: 'Fraud + Anomaly',
  fraud_risk_case_created: 'Fraud Alert',
  anomaly_alert_created: 'Anomaly Alert',
  dq_batch_failure: 'Batch Failure',
  feature_store_published: 'Feature Published',
  feature_drift_breach: 'Feature Drift',
  candidate_model_evaluated: 'Model Evaluated',
  forecast_produced: 'Forecast Produced',
  case_adjudicated: 'Case Adjudicated',
  customer_contact_required: 'Customer Contact',
}

export function InputTriggerPanel({ selectedId, onSelect, onRun, runDisabled, running, scenario }: InputTriggerPanelProps) {
  const [selectedEvidence, setSelectedEvidence] = useState<string[]>(['Transaction details', 'Rule hits', 'SHAP values'])

  const payload = scenario
    ? JSON.stringify(
        { ...getCasePayload(scenario.caseId), trigger: scenario.trigger },
        null,
        2,
      )
    : '{}'

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Input & Trigger</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <Label>Trigger</Label>
          <Select value={scenario?.trigger ?? 'fraud_anomaly_combined'} disabled>
            <SelectTrigger className="text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="fraud_anomaly_combined">{TRIGGER_LABELS.fraud_anomaly_combined}</SelectItem>
              <SelectItem value="fraud_risk_case_created">{TRIGGER_LABELS.fraud_risk_case_created}</SelectItem>
              <SelectItem value="anomaly_alert_created">{TRIGGER_LABELS.anomaly_alert_created}</SelectItem>
            </SelectContent>
          </Select>
          <p className="text-[10px] text-muted-foreground">Trigger is set by the selected scenario.</p>
        </div>

        <ScenarioPicker selectedId={selectedId} onSelect={onSelect} track="case-only" />

        <div className="space-y-2">
          <Label>Event Payload</Label>
          <CodeBlock value={payload} className="max-h-44" />
        </div>

        <div className="space-y-2">
          <Label>Sample evidence (display only)</Label>
          <p className="text-[10px] text-muted-foreground">Illustrative evidence types — does not change the run.</p>
          <div className="flex flex-wrap gap-1.5">
            {evidenceChips.map((item) => (
              <Chip
                key={item}
                label={item}
                variant="evidence"
                selected={selectedEvidence.includes(item)}
                className={selectedEvidence.includes(item) ? '' : 'opacity-45 saturate-50'}
                onClick={() =>
                  setSelectedEvidence((prev) =>
                    prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item],
                  )
                }
              />
            ))}
          </div>
        </div>

        <Button className="w-full" disabled={runDisabled} onClick={() => onRun()}>
          <Play className="h-4 w-4" />
          {running ? 'Running…' : 'Run Investigation Flow'}
        </Button>
      </CardContent>
    </Card>
  )
}

export function FlowSummaryStrip({ trigger }: { trigger?: string }) {
  const steps = ['Trigger', 'Fraud + Anomaly (parallel)', 'Workflow coordination', 'Human review']
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-muted/30 px-4 py-2 text-xs">
      <span className="font-medium text-muted-foreground">Flow:</span>
      {trigger && <Chip label={trigger.replace(/_/g, ' ')} variant="default" />}
      {steps.map((s, i) => (
        <span key={s} className="flex items-center gap-2">
          {i > 0 && <ArrowRight className="h-3 w-3 text-muted-foreground" />}
          <span>{s}</span>
        </span>
      ))}
    </div>
  )
}
