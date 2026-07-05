import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { JsonViewer } from '@/components/ui/JsonViewer'

interface TraceCard {
  title: string
  content: string | Record<string, unknown> | unknown[]
}

export function TracePanel({ cards }: { cards: TraceCard[] }) {
  return (
    <div className="space-y-3">
      {cards.map((card) => (
        <Card key={card.title}>
          <CardHeader className="pb-2">
            <CardTitle>{card.title}</CardTitle>
          </CardHeader>
          <CardContent>
            {typeof card.content === 'string' ? (
              <p className="text-sm text-muted-foreground">{card.content}</p>
            ) : (
              <JsonViewer data={card.content} collapsed />
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
