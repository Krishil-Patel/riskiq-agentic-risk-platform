import { Link, NavLink } from 'react-router-dom'
import { BrainCircuit, LayoutDashboard, ScrollText, Settings, Activity, ClipboardCheck, GitBranch, LineChart, Wrench } from 'lucide-react'
import { cn } from '@/lib/utils'
import { getLabSnapshot, getAdjudicatedCaseId } from '@/lib/flow/journeyFlowSession'
import { resolveCommunicationScenarioId } from '@/data/scenarios'

const platformNav = [
  { to: '/test-runs', label: 'Test Runs', icon: Activity },
  { to: '/approvals', label: 'Approvals', icon: ClipboardCheck },
  { to: '/memory', label: 'Cognee Memory', icon: BrainCircuit },
  { to: '/logs', label: 'Logs', icon: ScrollText },
  { to: '/settings', label: 'Settings', icon: Settings },
]

const batchHealthLabs = [{ to: '/labs/operations/batch', label: 'Batch Control', subtitle: 'Batch health and data quality' }]

const featureModelLabs = [
  { to: '/labs/operations/features', label: 'Feature Analysis', subtitle: 'Feature drift and publication review' },
  { to: '/labs/operations/validation', label: 'Model Validation', subtitle: 'Validation and model risk review' },
]

const investigationLabs = [{ to: '/labs/case-investigation', label: 'Case Investigation', subtitle: 'Fraud, anomaly, and workflow coordination' }]

const communicationLabs = [{ to: '/labs/communication', label: 'Customer Communication', subtitle: 'Post-adjudication outreach and approval' }]

const forecastReportingLabs = [
  { to: '/labs/forecast', label: 'Forecast Explanation', subtitle: 'Forecast vs actual explanation' },
  { to: '/labs/reporting', label: 'Reporting', subtitle: 'Narrative and stakeholder reporting' },
]

type LabNavItem = {
  to: string
  label: string
  subtitle: string
  state?: Record<string, unknown>
}

function LabGroup({
  title,
  icon: Icon,
  items,
}: {
  title: string
  icon: React.ComponentType<{ className?: string }>
  items: LabNavItem[]
}) {
  return (
    <div className="space-y-2">
      <div className="eyebrow flex items-center gap-2 px-3 py-2 text-sm text-muted-foreground">
        <Icon className="h-3.5 w-3.5 shrink-0" />
        {title}
      </div>
      <ul className="space-y-0.5">
        {items.map((item) => (
          <li key={item.to}>
            <NavLink
              to={item.to}
              state={item.state}
              className={({ isActive }) =>
                cn(
                  'shell-reveal block rounded-2xl border px-3 py-3 text-center transition-[transform,background-color,border-color,color,box-shadow] duration-200 md:px-3.5 md:text-left',
                  isActive
                    ? 'border-primary/45 bg-primary/12 text-primary shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_14%,transparent),0_0_28px_color-mix(in_srgb,var(--color-primary)_16%,transparent)]'
                    : 'border-transparent text-muted-foreground hover:-translate-y-0.5 hover:border-border/70 hover:bg-muted/60 hover:text-foreground',
                )
              }
            >
              <span className="display-face block text-[0.9rem] font-bold leading-tight tracking-[0.1em] md:text-base">{item.label}</span>
              <span className="mt-1 hidden text-xs leading-relaxed tracking-[0.04em] text-muted-foreground md:block">{item.subtitle}</span>
            </NavLink>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function Sidebar() {
  const operationsJourneyId = 'operations_mlops'
  const fraudJourneyId = 'fraud_case_lifecycle'
  const forecastJourneyId = 'forecast_reporting'

  const batchSnapshot = getLabSnapshot(operationsJourneyId, 'batch')
  const featureSnapshot = getLabSnapshot(operationsJourneyId, 'feature')
  const validationSnapshot = getLabSnapshot(operationsJourneyId, 'validation')
  const caseSnapshot = getLabSnapshot(fraudJourneyId, 'case')
  const communicationScenarioId = resolveCommunicationScenarioId(
    getLabSnapshot(fraudJourneyId, 'communication')?.scenarioId ?? 'post_adjudication_draft',
    getAdjudicatedCaseId(fraudJourneyId),
  )
  const forecastSnapshot = getLabSnapshot(forecastJourneyId, 'forecast')

  const batchHealthNav: LabNavItem[] = [
    {
      ...batchHealthLabs[0],
      state: {
        journeyId: operationsJourneyId,
        scenarioId: batchSnapshot?.scenarioId ?? 'batch_failure_triage',
        journeyStepId: 'batch',
      },
    },
  ]

  const featureModelNav: LabNavItem[] = [
    {
      ...featureModelLabs[0],
      state: {
        journeyId: operationsJourneyId,
        scenarioId: featureSnapshot?.scenarioId ?? 'feature_publication_review',
        journeyStepId: 'features',
      },
    },
    {
      ...featureModelLabs[1],
      state: {
        journeyId: operationsJourneyId,
        scenarioId: validationSnapshot?.scenarioId ?? 'candidate_model_validation',
        journeyStepId: 'validation',
      },
    },
  ]

  const investigationNav: LabNavItem[] = [
    {
      ...investigationLabs[0],
      state: {
        journeyId: fraudJourneyId,
        scenarioId: caseSnapshot?.scenarioId ?? 'tier3_velocity_spike',
        journeyStepId: 'investigate',
      },
    },
  ]

  const communicationNav: LabNavItem[] = [
    {
      ...communicationLabs[0],
      state: {
        journeyId: fraudJourneyId,
        scenarioId: communicationScenarioId,
        journeyStepId: 'communicate',
      },
    },
  ]

  const forecastReportingNav: LabNavItem[] = [
    {
      ...forecastReportingLabs[0],
      state: {
        journeyId: forecastJourneyId,
        scenarioId: forecastSnapshot?.scenarioId ?? 'forecast_large_miss',
        journeyStepId: 'explain',
      },
    },
    forecastReportingLabs[1],
  ]

  return (
    <aside className="glass-panel sticky top-0 relative flex h-screen self-start w-[132px] shrink-0 flex-col border-r border-sidebar-border bg-sidebar/95 text-sidebar-foreground md:w-[292px]">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-28 bg-[radial-gradient(circle_at_top,rgba(93,225,245,0.18),transparent_70%)]" />
      <div className="border-b border-sidebar-border px-4 py-4">
        <Link to="/" className="shell-reveal flex items-center justify-center gap-3 md:justify-start">
          <div className="flex h-12 w-12 items-center justify-center rounded-[1.35rem] border border-primary/35 bg-primary/10 p-1.5 shadow-[0_0_24px_color-mix(in_srgb,var(--color-primary)_16%,transparent)]">
            <img src="/riskiq-logo.png" alt="RiskIQ logo" className="h-full w-full object-contain" />
          </div>
          <div className="hidden md:block">
            <p className="display-face normal-case text-[1.7rem] font-bold leading-none tracking-[0.14em] text-[var(--data-ink)]">RiskIQ</p>
            <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Operations Console</p>
          </div>
        </Link>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4">
        <ul className="space-y-1">
          <li>
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                cn(
                  'shell-reveal stagger-2 flex items-center gap-3 rounded-2xl border px-3 py-3 text-base transition-[transform,background-color,border-color,color,box-shadow] duration-200',
                  isActive
                    ? 'border-primary/45 bg-primary/12 font-medium text-primary shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_14%,transparent),0_0_28px_color-mix(in_srgb,var(--color-primary)_16%,transparent)]'
                    : 'border-transparent text-muted-foreground hover:-translate-y-0.5 hover:border-border/70 hover:bg-muted/60 hover:text-foreground',
                )
              }
            >
              <LayoutDashboard className="h-[1.125rem] w-[1.125rem] shrink-0" />
              <span className="display-face text-base tracking-[0.1em]">Overview</span>
            </NavLink>
          </li>
        </ul>

        <p className="eyebrow mb-3 mt-6 px-3 text-center text-muted-foreground md:text-left">Labs</p>
        <div className="space-y-4 rounded-[1.35rem] border border-sidebar-border bg-muted/22 p-3">
          <LabGroup title="1. Batch Health" icon={Wrench} items={batchHealthNav} />
          <LabGroup title="2. Feature & Model Lifecycle" icon={Activity} items={featureModelNav} />
          <LabGroup title="3. Case Investigation" icon={GitBranch} items={investigationNav} />
          <LabGroup title="4. Customer Communication" icon={ClipboardCheck} items={communicationNav} />
          <LabGroup title="5. Forecast & Reporting" icon={LineChart} items={forecastReportingNav} />
        </div>

        <p className="eyebrow mb-3 mt-6 px-3 text-center text-muted-foreground md:text-left">Platform</p>
        <ul className="space-y-1">
          {platformNav.map(({ to, label, icon: Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
              className={({ isActive }) =>
                cn(
                  'shell-reveal stagger-3 flex items-center justify-center gap-3 rounded-2xl border px-3 py-3 text-base transition-[transform,background-color,border-color,color,box-shadow] duration-200 md:justify-start',
                  isActive
                    ? 'border-primary/45 bg-primary/12 font-medium text-primary shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_14%,transparent),0_0_28px_color-mix(in_srgb,var(--color-primary)_16%,transparent)]'
                    : 'border-transparent text-muted-foreground hover:-translate-y-0.5 hover:border-border/70 hover:bg-muted/60 hover:text-foreground',
                )
              }
              >
                <Icon className="h-[1.125rem] w-[1.125rem] shrink-0" />
                <span className="display-face hidden text-base tracking-[0.1em] md:inline">{label}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  )
}
