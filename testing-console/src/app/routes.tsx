import { Suspense, lazy } from 'react'
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { LoadingState } from '@/components/ui/EmptyState'

const OverviewPage = lazy(() => import('@/pages/OverviewPage').then((module) => ({ default: module.OverviewPage })))
const CaseInvestigationLab = lazy(() => import('@/pages/CaseInvestigationLab').then((module) => ({ default: module.CaseInvestigationLab })))
const ForecastLab = lazy(() => import('@/pages/ForecastLab').then((module) => ({ default: module.ForecastLab })))
const CommunicationLab = lazy(() => import('@/pages/CommunicationLab').then((module) => ({ default: module.CommunicationLab })))
const ReportingLab = lazy(() => import('@/pages/ReportingLab').then((module) => ({ default: module.ReportingLab })))
const BatchControlLab = lazy(() => import('@/pages/OperationsAgentLab').then((module) => ({ default: module.BatchControlLab })))
const FeatureAnalysisLab = lazy(() => import('@/pages/OperationsAgentLab').then((module) => ({ default: module.FeatureAnalysisLab })))
const ModelValidationLab = lazy(() => import('@/pages/OperationsAgentLab').then((module) => ({ default: module.ModelValidationLab })))
const TestRunsPage = lazy(() => import('@/pages/TestRunsPage').then((module) => ({ default: module.TestRunsPage })))
const EventSimulatorPage = lazy(() => import('@/pages/EventSimulatorPage').then((module) => ({ default: module.EventSimulatorPage })))
const ApprovalsPage = lazy(() => import('@/pages/ApprovalsPage').then((module) => ({ default: module.ApprovalsPage })))
const LogsPage = lazy(() => import('@/pages/LogsPage').then((module) => ({ default: module.LogsPage })))
const DesignSystemPage = lazy(() => import('@/pages/DesignSystemPage').then((module) => ({ default: module.DesignSystemPage })))
const Settings = lazy(() => import('@/pages/Settings').then((module) => ({ default: module.Settings })))
const AgentPage = lazy(() => import('@/pages/AgentPage').then((module) => ({ default: module.AgentPage })))
const CogneeMemoryLogPage = lazy(() => import('@/pages/CogneeMemoryLogPage').then((module) => ({ default: module.CogneeMemoryLogPage })))

function withSuspense(element: React.ReactNode) {
  return (
    <Suspense fallback={<LoadingState message="Loading page…" />}>
      {element}
    </Suspense>
  )
}

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true, element: withSuspense(<OverviewPage />) },
      { path: 'labs/case-investigation', element: withSuspense(<CaseInvestigationLab />) },
      { path: 'labs/operations/batch', element: withSuspense(<BatchControlLab />) },
      { path: 'labs/operations/features', element: withSuspense(<FeatureAnalysisLab />) },
      { path: 'labs/operations/validation', element: withSuspense(<ModelValidationLab />) },
      { path: 'labs/forecast', element: withSuspense(<ForecastLab />) },
      { path: 'labs/communication', element: withSuspense(<CommunicationLab />) },
      { path: 'labs/reporting', element: withSuspense(<ReportingLab />) },
      { path: 'test-runs', element: withSuspense(<TestRunsPage />) },
      { path: 'simulator', element: withSuspense(<EventSimulatorPage />) },
      { path: 'approvals', element: withSuspense(<ApprovalsPage />) },
      { path: 'memory', element: withSuspense(<CogneeMemoryLogPage />) },
      { path: 'logs', element: withSuspense(<LogsPage />) },
      { path: 'design-system', element: withSuspense(<DesignSystemPage />) },
      { path: 'agents/:id', element: withSuspense(<AgentPage />) },
      { path: 'settings', element: withSuspense(<Settings />) },
      { path: 'playground', element: <Navigate to="/labs/case-investigation" replace /> },
      { path: 'history', element: <Navigate to="/test-runs" replace /> },
      { path: 'archive', element: <Navigate to="/" replace /> },
    ],
  },
])

export function AppRouter() {
  return <RouterProvider router={router} />
}
