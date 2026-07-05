import { resolveUseMock, useApiHealth } from '@/hooks/useApiHealth'
import { FlowPlayground } from '@/pages/FlowPlayground'

export function PlaygroundPage({ defaultCategory }: { defaultCategory?: 'case' | 'forecast' | 'communication' }) {
  const useMock = resolveUseMock()
  const { status } = useApiHealth(!useMock)
  const apiDisconnected = !useMock && status === 'disconnected'
  return <FlowPlayground defaultCategory={defaultCategory} apiDisconnected={apiDisconnected} />
}
