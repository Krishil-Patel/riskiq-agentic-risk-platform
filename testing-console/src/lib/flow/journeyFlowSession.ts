import type { AgentId } from '@/lib/agentRegistry'
import type { JourneyId } from '@/data/journeys'
import type { AgentFlowState, ApiCallLog, ContextSource, FlowPhase, MemoryEvent, RunResult } from '@/types'

export type JourneyLabKey =
  | 'batch'
  | 'feature'
  | 'validation'
  | 'case'
  | 'forecast'
  | 'communication'
  | 'reporting'

const STORAGE_KEY = 'journey_flow_v1'

export interface LabRunnerSnapshot {
  scenarioId: string | null
  phase: FlowPhase
  agents: AgentFlowState[]
  apiCalls: ApiCallLog[]
  runResult: RunResult | null
  lastThreadIds: Partial<Record<AgentId, string>>
  activeRunId: string | null
  adjudicationComplete: boolean
}

export interface ReportingLabSnapshot {
  reportId: string
  phase: 'idle' | 'running' | 'completed' | 'interrupted'
  threadId: string | null
  memoryContext: string | null
  memoryEvents: MemoryEvent[]
  contextSources?: ContextSource[]
}

interface JourneyFlowStore {
  adjudicatedCaseId?: string
  labs: Partial<Record<JourneyLabKey, LabRunnerSnapshot>>
  reporting?: ReportingLabSnapshot
}

type JourneyFlowRegistry = Partial<Record<JourneyId, JourneyFlowStore>>

function loadRegistry(): JourneyFlowRegistry {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as JourneyFlowRegistry) : {}
  } catch {
    return {}
  }
}

function saveRegistry(registry: JourneyFlowRegistry): void {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(registry))
  } catch {
    // ignore quota errors
  }
}

function ensureStore(registry: JourneyFlowRegistry, journeyId: JourneyId): JourneyFlowStore {
  if (!registry[journeyId]) {
    registry[journeyId] = { labs: {} }
  }
  return registry[journeyId]!
}

export function getLabSnapshot(journeyId: JourneyId, labKey: JourneyLabKey): LabRunnerSnapshot | null {
  return loadRegistry()[journeyId]?.labs[labKey] ?? null
}

export function saveLabSnapshot(
  journeyId: JourneyId,
  labKey: JourneyLabKey,
  snapshot: LabRunnerSnapshot,
): void {
  const registry = loadRegistry()
  const store = ensureStore(registry, journeyId)
  store.labs[labKey] = snapshot
  saveRegistry(registry)
}

export function getReportingSnapshot(journeyId: JourneyId): ReportingLabSnapshot | null {
  return loadRegistry()[journeyId]?.reporting ?? null
}

export function saveReportingSnapshot(journeyId: JourneyId, snapshot: ReportingLabSnapshot): void {
  const registry = loadRegistry()
  const store = ensureStore(registry, journeyId)
  store.reporting = snapshot
  saveRegistry(registry)
}

export function getAdjudicatedCaseId(journeyId: JourneyId): string | null {
  return loadRegistry()[journeyId]?.adjudicatedCaseId ?? null
}

export function setAdjudicatedCaseId(journeyId: JourneyId, caseId: string): void {
  const registry = loadRegistry()
  const store = ensureStore(registry, journeyId)
  store.adjudicatedCaseId = caseId
  saveRegistry(registry)
}

export function clearAdjudicatedCaseId(journeyId: JourneyId): void {
  const registry = loadRegistry()
  const store = registry[journeyId]
  if (!store) return
  delete store.adjudicatedCaseId
  saveRegistry(registry)
}

export function clearJourneyFlow(journeyId: JourneyId): void {
  const registry = loadRegistry()
  delete registry[journeyId]
  saveRegistry(registry)
}
