import { Link } from 'react-router-dom'
import { ArrowRight, BookOpen } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import type { JourneyId } from '@/data/journeys'

interface DemoStep {
  number: number
  title: string
  description: string
  to: string
  state: { journeyId: JourneyId; scenarioId?: string; reportId?: string }
}

const DEMO_STEPS: DemoStep[] = [
  {
    number: 1,
    title: 'Prepare memory',
    description: 'Open Settings to prepare memory context before starting the workflow.',
    to: '/settings',
    state: { journeyId: 'operations_mlops', scenarioId: 'batch_failure_triage' },
  },
  {
    number: 2,
    title: 'Operations kickoff',
    description: 'Triage the failed batch run and start the Batch/Model Readiness journey.',
    to: '/labs/operations/batch',
    state: { journeyId: 'operations_mlops', scenarioId: 'batch_failure_triage' },
  },
  {
    number: 3,
    title: 'Feature drift review',
    description: 'Review the latest feature publication drift with Feature Analysis and linked memory context.',
    to: '/labs/operations/features',
    state: { journeyId: 'operations_mlops', scenarioId: 'feature_publication_review' },
  },
  {
    number: 4,
    title: 'Model risk validation',
    description: 'Validate the current candidate model against controls before promotion.',
    to: '/labs/operations/validation',
    state: { journeyId: 'operations_mlops', scenarioId: 'candidate_model_validation' },
  },
  {
    number: 5,
    title: 'Investigation review',
    description: 'Run fraud and anomaly investigation together, then complete adjudication for the same case storyline.',
    to: '/labs/case-investigation',
    state: { journeyId: 'fraud_case_lifecycle', scenarioId: 'tier3_velocity_spike' },
  },
  {
    number: 6,
    title: 'Customer communication',
    description: 'Draft the follow-up message after adjudication using the linked workflow outcome.',
    to: '/labs/communication',
    state: { journeyId: 'fraud_case_lifecycle', scenarioId: 'post_adjudication_draft' },
  },
  {
    number: 7,
    title: 'Forecast variance',
    description: 'Explain the forecast miss that follows the same recovered operational lineage.',
    to: '/labs/forecast',
    state: { journeyId: 'forecast_reporting', scenarioId: 'forecast_large_miss' },
  },
  {
    number: 8,
    title: 'Executive report',
    description: 'Generate the report draft tied to the same forecast run and review checkpoint.',
    to: '/labs/reporting',
    state: { journeyId: 'forecast_reporting', reportId: 'forecast_run_daily_003:daily' },
  },
]

export function GuidedDemoCard() {
  return (
    <Card className="panel-reveal stagger-3 overflow-hidden">
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-2">
            <BookOpen className="mt-1 h-4 w-4 text-primary" />
            <div>
              <CardTitle className="text-base">Recommended path</CardTitle>
              <p className="mt-2 max-w-3xl text-xs leading-relaxed text-muted-foreground">
                Prepare memory first, then follow the full operating sequence across operations, investigation, communication, forecast, and reporting.
              </p>
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent className="grid gap-3 pt-0 sm:grid-cols-2 xl:grid-cols-4">
        {DEMO_STEPS.map((step) => (
          <div
            key={step.number}
            className="flex flex-col justify-between rounded-[1.2rem] border border-border/80 bg-muted/24 p-4 transition-transform duration-200 hover:-translate-y-1"
          >
            <div>
              <p className="eyebrow text-muted-foreground">
                Step {step.number}
              </p>
              <p className="display-face mt-2 text-lg font-bold tracking-[0.1em] text-[var(--data-ink)]">{step.title}</p>
              <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{step.description}</p>
            </div>
            <Button variant="secondary" size="sm" className="mt-4 w-full" asChild>
              <Link to={step.to} state={step.state}>
                Open
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}
