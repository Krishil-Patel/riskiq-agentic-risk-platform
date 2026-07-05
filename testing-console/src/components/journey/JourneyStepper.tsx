import { Link } from 'react-router-dom'
import { Check, Circle, Lock } from 'lucide-react'
import type { Journey, JourneyStepStatus } from '@/data/journeys'
import { resolveCommunicationScenarioId } from '@/data/scenarios'
import { getAdjudicatedCaseId } from '@/lib/flow/journeyFlowSession'
import type { JourneyId } from '@/data/journeys'
import { cn } from '@/lib/utils'

interface JourneyStepperProps {
  journey: Journey
  currentStepId: string
  stepStatus: Record<string, JourneyStepStatus>
  journeyId?: string
  className?: string
}

const statusStyles: Record<JourneyStepStatus, string> = {
  pending: 'border-border bg-muted/30 text-muted-foreground',
  active: 'border-primary bg-primary/10 text-primary',
  complete: 'border-success/50 bg-success/10 text-success',
  blocked: 'border-warning/50 bg-warning/10 text-warning',
}

function StepIcon({ status }: { status: JourneyStepStatus }) {
  if (status === 'complete') return <Check className="h-3 w-3" />
  if (status === 'blocked') return <Lock className="h-3 w-3" />
  return <Circle className="h-2.5 w-2.5" />
}

export function JourneyStepper({
  journey,
  currentStepId,
  stepStatus,
  journeyId,
  className,
}: JourneyStepperProps) {
  return (
    <div className={cn('rounded-lg border border-border bg-muted/20 px-4 py-3', className)}>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Journey</p>
          <p className="text-sm font-medium">{journey.label}</p>
        </div>
        <p className="max-w-md text-xs text-muted-foreground">{journey.goal}</p>
      </div>
      <ol className="flex flex-wrap items-center gap-1">
        {journey.steps.map((step, index) => {
          const status = stepStatus[step.id] ?? (step.id === currentStepId ? 'active' : 'pending')
          const isLast = index === journey.steps.length - 1
          const isBlocked = status === 'blocked'
          const adjudicatedCaseId =
            (journeyId as JourneyId | undefined)
              ? getAdjudicatedCaseId(journeyId as JourneyId)
              : null
          const resolvedScenarioId =
            step.id === 'communicate'
              ? resolveCommunicationScenarioId(step.scenarioId, adjudicatedCaseId)
              : step.scenarioId
          const linkState = {
            journeyId: journeyId ?? journey.id,
            journeyStepId: step.id,
            ...(resolvedScenarioId ? { scenarioId: resolvedScenarioId } : {}),
            ...(step.reportId ? { reportId: step.reportId } : {}),
          }
          const stepClassName = cn(
            'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors',
            statusStyles[status],
            step.id === currentStepId && !isBlocked && 'ring-1 ring-primary/30',
            isBlocked && 'cursor-not-allowed opacity-80',
            !isBlocked && 'hover:opacity-90',
          )

          return (
            <li key={step.id} className="flex items-center gap-1">
              {isBlocked ? (
                <span
                  className={stepClassName}
                  title="Complete the previous step first"
                  aria-disabled
                >
                  <StepIcon status={status} />
                  {step.label}
                </span>
              ) : (
                <Link to={step.labPath} state={linkState} className={stepClassName}>
                  <StepIcon status={status} />
                  {step.label}
                </Link>
              )}
              {!isLast && <span className="text-muted-foreground/50">→</span>}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
