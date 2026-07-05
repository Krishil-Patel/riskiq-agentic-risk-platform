import { useParams, Link } from 'react-router-dom'
import { AGENTS, type AgentId } from '@/lib/agentRegistry'
import { caseScenarios, forecastScenarios, communicationScenarios } from '@/data/scenarios'
import { AgentCard } from '@/components/agents/AgentCard'
import { PipelineStep } from '@/components/pipeline/PipelineStep'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Play } from 'lucide-react'

function playgroundLink(agentId: AgentId): { to: string; scenarioId?: string } {
  if (agentId === 5) {
    return { to: '/labs/forecast', scenarioId: forecastScenarios[0]?.id }
  }
  if (agentId === 6) {
    return { to: '/labs/communication', scenarioId: communicationScenarios[0]?.id }
  }
  if (agentId === 9) {
    return { to: '/labs/reporting' }
  }
  return { to: '/labs/case-investigation', scenarioId: caseScenarios[0]?.id }
}

export function AgentPage() {
  const { id } = useParams()
  const agentId = Number(id) as AgentId
  const agent = AGENTS[agentId]
  const link = agent ? playgroundLink(agentId) : null

  if (!agent) {
    return <p>Unknown agent</p>
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">{agent.label}</h1>
        <p className="text-sm text-muted-foreground">Backend: {agent.backendContext}</p>
        {agent.disclaimer && (
          <p className="mt-2 text-xs text-warning">{agent.disclaimer}</p>
        )}
      </div>

      <AgentCard agentId={agentId} description={`Nodes: ${agent.nodes.join(' → ')}`} />

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Graph Nodes</CardTitle>
          <Button size="sm" asChild>
            <Link to={link!.to} state={link!.scenarioId ? { scenarioId: link!.scenarioId } : undefined}>
              <Play className="h-3.5 w-3.5" />
              Open Lab
            </Link>
          </Button>
        </CardHeader>
        <CardContent>
          <PipelineStep
            agentId={agentId}
            status="pending"
            nodes={agent.nodes.map((n) => ({ node: n, status: 'pending', latency_ms: 0, tools: n === 'assemble_evidence' ? agent.tools : agent.conceptualTools }))}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Allow-listed Tools</CardTitle></CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {(agent.tools ?? agent.conceptualTools ?? agent.nodes).map((t) => (
            <span key={t} className="rounded border border-border bg-muted px-2 py-1 font-mono text-xs">{t}</span>
          ))}
        </CardContent>
      </Card>
    </div>
  )
}
