import { useState } from 'react'
import { AGENTS, AGENT_CHIP_CLASSES } from '@/lib/agentRegistry'
import type { Scenario, ScenarioCategory } from '@/data/scenarios'
import {
  batchScenarios,
  caseScenarios,
  communicationScenarios,
  featureScenarios,
  forecastScenarios,
  getHeroAndVariantsForCategory,
  validationScenarios,
} from '@/data/scenarios'
import { cn } from '@/lib/utils'
import { TabbedPanel, TabbedPanelContent, TabbedPanelList, TabbedPanelTrigger } from '@/components/ui/TabbedPanel'
import { ChevronDown } from 'lucide-react'

export type ScenarioPickerTrack =
  | 'operations-batch'
  | 'operations-feature'
  | 'operations-validation'
  | 'case-workflow'
  | 'forecast-reporting'
  | 'case-only'
  | 'communication-only'
  | 'forecast-only'

const trackConfig: Record<ScenarioPickerTrack, { defaultTab: string; tabs: { id: string; label: string; category: ScenarioCategory }[] }> = {
  'operations-batch': {
    defaultTab: 'batch',
    tabs: [{ id: 'batch', label: 'Batch', category: 'batch' }],
  },
  'operations-feature': {
    defaultTab: 'features',
    tabs: [{ id: 'features', label: 'Features', category: 'feature' }],
  },
  'operations-validation': {
    defaultTab: 'validation',
    tabs: [{ id: 'validation', label: 'Validation', category: 'validation' }],
  },
  'case-workflow': {
    defaultTab: 'cases',
    tabs: [
      { id: 'cases', label: 'Cases', category: 'case' },
      { id: 'communication', label: 'Communication', category: 'communication' },
    ],
  },
  'forecast-reporting': {
    defaultTab: 'forecasts',
    tabs: [{ id: 'forecasts', label: 'Forecasts', category: 'forecast' }],
  },
  'case-only': {
    defaultTab: 'cases',
    tabs: [{ id: 'cases', label: 'Cases', category: 'case' }],
  },
  'communication-only': {
    defaultTab: 'communication',
    tabs: [{ id: 'communication', label: 'Communication', category: 'communication' }],
  },
  'forecast-only': {
    defaultTab: 'forecasts',
    tabs: [{ id: 'forecasts', label: 'Forecasts', category: 'forecast' }],
  },
}

interface ScenarioPickerProps {
  selectedId: string | null
  onSelect: (scenario: Scenario) => void
  track?: ScenarioPickerTrack
  showSelectedDetail?: boolean
}

function compactScenarioName(scenario: Scenario): string {
  const normalizedLabel = scenario.label.replace(/^Variant:\s*/i, '').trim()
  const colonLabel = normalizedLabel.includes(':') ? normalizedLabel.split(':').slice(1).join(':').trim() : normalizedLabel
  const customerMatch = scenario.description.match(/for\s+([^()]+?)\s+\(case_/i) ?? scenario.description.match(/^([^—]+)\s+—/)
  if (customerMatch?.[1]) return customerMatch[1].trim()
  return colonLabel
}

export function SelectedScenarioDetail({ scenario }: { scenario: Scenario }) {
  return (
    <div className="rounded-[1rem] border border-border/80 bg-muted/18 p-3">
      <p className="display-face text-sm font-semibold tracking-[0.08em] text-[var(--data-ink)]">{scenario.label}</p>
      <p className="mt-2 text-sm leading-relaxed text-foreground/92">{scenario.description}</p>
      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{scenario.story}</p>
    </div>
  )
}

function ScenarioCard({
  scenario,
  selectedId,
  onSelect,
  compact,
}: {
  scenario: Scenario
  selectedId: string | null
  onSelect: (scenario: Scenario) => void
  compact?: boolean
}) {
  const tier = scenario.category === 'case' ? scenario.riskTier : null

  return (
    <button
      type="button"
      onClick={() => onSelect(scenario)}
      className={cn(
        'w-full rounded-lg border p-3 text-left transition-colors',
        selectedId === scenario.id
          ? 'border-primary bg-primary/5'
          : 'border-border hover:border-primary/40 hover:bg-muted/30',
        compact && 'p-2.5',
      )}
    >
      <p className={cn('font-medium leading-snug text-foreground', compact ? 'text-sm' : 'text-[0.95rem]')}>{compactScenarioName(scenario)}</p>
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        {tier && (
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
            {tier}
          </span>
        )}
        {scenario.agents.map((id) => (
          <span
            key={id}
            className={cn(
              'rounded px-1.5 py-0.5 text-[10px] font-medium',
              AGENT_CHIP_CLASSES[AGENTS[id].accent],
            )}
          >
            {AGENTS[id].shortName}
          </span>
        ))}
      </div>
    </button>
  )
}

function ScenarioList({
  category,
  selectedId,
  onSelect,
  showSelectedDetail = true,
}: {
  category: ScenarioCategory
  selectedId: string | null
  onSelect: (scenario: Scenario) => void
  showSelectedDetail?: boolean
}) {
  const { heroes, variantsByHero } = getHeroAndVariantsForCategory(category)
  const [variantsOpen, setVariantsOpen] = useState(false)
  const allVariants = Object.values(variantsByHero).flat()
  const selectedScenario = [...heroes, ...allVariants].find((scenario) => scenario.id === selectedId) ?? heroes[0] ?? allVariants[0] ?? null

  return (
    <div className="space-y-3">
      <div className="max-h-72 space-y-2 overflow-y-auto">
        {heroes.map((scenario) => (
          <ScenarioCard key={scenario.id} scenario={scenario} selectedId={selectedId} onSelect={onSelect} />
        ))}

        {allVariants.length > 0 && (
          <details
            open={variantsOpen}
            onToggle={(e) => setVariantsOpen((e.target as HTMLDetailsElement).open)}
            className="rounded-lg border border-dashed border-border"
          >
            <summary className="flex cursor-pointer list-none items-center gap-1.5 px-3 py-2 text-xs font-medium text-muted-foreground hover:text-foreground [&::-webkit-details-marker]:hidden">
              <ChevronDown className={cn('h-3.5 w-3.5 transition-transform', variantsOpen && 'rotate-180')} />
              Advanced variants ({allVariants.length})
            </summary>
            <div className="space-y-2 border-t border-border/50 p-2">
              {allVariants.map((scenario) => (
                <ScenarioCard
                  key={scenario.id}
                  scenario={scenario}
                  selectedId={selectedId}
                  onSelect={onSelect}
                  compact
                />
              ))}
            </div>
          </details>
        )}
      </div>

      {showSelectedDetail && selectedScenario && <SelectedScenarioDetail scenario={selectedScenario} />}
    </div>
  )
}

function itemsForTrack(track: ScenarioPickerTrack, tabId: string): ScenarioCategory {
  const tab = trackConfig[track].tabs.find((t) => t.id === tabId)
  return tab?.category ?? 'case'
}

export function ScenarioPicker({ selectedId, onSelect, track = 'case-only', showSelectedDetail = true }: ScenarioPickerProps) {
  const config = trackConfig[track]
  const singleTab = config.tabs.length === 1

  if (singleTab) {
    const tab = config.tabs[0]
    return (
      <TabbedPanel defaultValue={tab.id}>
        <TabbedPanelList>
          <TabbedPanelTrigger value={tab.id}>{tab.label}</TabbedPanelTrigger>
        </TabbedPanelList>
        <TabbedPanelContent value={tab.id}>
          <ScenarioList category={tab.category} selectedId={selectedId} onSelect={onSelect} showSelectedDetail={showSelectedDetail} />
        </TabbedPanelContent>
      </TabbedPanel>
    )
  }

  return (
    <TabbedPanel defaultValue={config.defaultTab}>
      <TabbedPanelList>
        {config.tabs.map((tab) => (
          <TabbedPanelTrigger key={tab.id} value={tab.id}>
            {tab.label}
          </TabbedPanelTrigger>
        ))}
      </TabbedPanelList>
      {config.tabs.map((tab) => (
        <TabbedPanelContent key={tab.id} value={tab.id}>
          <ScenarioList
            category={itemsForTrack(track, tab.id)}
            selectedId={selectedId}
            onSelect={onSelect}
            showSelectedDetail={showSelectedDetail}
          />
        </TabbedPanelContent>
      ))}
    </TabbedPanel>
  )
}

// Keep exports for backward compatibility if anything imported the arrays directly
export {
  batchScenarios,
  featureScenarios,
  validationScenarios,
  caseScenarios,
  forecastScenarios,
  communicationScenarios,
}
