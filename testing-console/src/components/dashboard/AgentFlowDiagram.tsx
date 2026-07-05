import { ArrowDown } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

const flows = [
  {
    title: 'Fraud-risk case',
    steps: ['Fraud-risk case created', 'Fraud Analysis', 'Workflow Coordination', 'Human Adjudication', 'Customer Communication if required'],
  },
  {
    title: 'Anomaly alert',
    steps: ['Anomaly alert created', 'Anomaly Analysis', 'Workflow Coordination', 'Human Adjudication'],
  },
  {
    title: 'Forecast produced',
    steps: ['Forecast produced', 'Forecast Explanation', 'Reporting / Insights'],
  },
]

export function AgentFlowDiagram() {
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      {flows.map((flow) => (
        <Card key={flow.title}>
          <CardHeader className="pb-2">
            <CardTitle>{flow.title}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1">
            {flow.steps.map((step, i) => (
              <div key={step}>
                <p className="rounded-md bg-muted/50 px-3 py-2 text-xs">{step}</p>
                {i < flow.steps.length - 1 && (
                  <div className="flex justify-center py-0.5 text-muted-foreground">
                    <ArrowDown className="h-3 w-3" />
                  </div>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
