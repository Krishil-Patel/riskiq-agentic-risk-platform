import { Download } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input, Textarea, Label } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Card, CardContent } from '@/components/ui/card'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { Chip } from '@/components/ui/Chip'
import { Alert } from '@/components/ui/Alert'
import { JsonViewer } from '@/components/ui/JsonViewer'

const colorTokens = [
  { name: 'Primary', var: '--color-primary', light: '#2563eb', dark: '#3b82f6' },
  { name: 'Success', var: '--color-success', light: '#10b981', dark: '#10b981' },
  { name: 'Warning', var: '--color-warning', light: '#f59e0b', dark: '#f59e0b' },
  { name: 'Error', var: '--color-destructive', light: '#ef4444', dark: '#ef4444' },
  { name: 'Info', var: '--color-info', light: '#0ea5e9', dark: '#0ea5e9' },
  { name: 'Agent Fraud', var: '--color-agent-fraud' },
  { name: 'Agent Reporting', var: '--color-agent-reporting' },
  { name: 'Code BG', var: '--color-code-bg' },
]

const badgeStatuses = ['completed', 'running', 'pending', 'queued', 'failed', 'success', 'info', 'warning', 'error'] as const

const sampleJson = {
  case_id: 'case_001',
  fraud_score: 0.91,
  note: 'This_is_a_very_long_unbroken_string_to_demonstrate_word_wrapping_in_json_viewer_components',
}

export function DesignSystemPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Design System</h1>
        <p className="text-sm text-muted-foreground">Component library and design tokens for the Agentic Testing Console</p>
      </div>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Color Tokens</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {colorTokens.map((token) => (
            <Card key={token.name}>
              <CardContent className="flex items-center gap-3 p-4">
                <div className="h-10 w-10 rounded-lg border border-border" style={{ background: `var(${token.var})` }} />
                <div>
                  <p className="text-sm font-medium">{token.name}</p>
                  <p className="text-[10px] text-muted-foreground">{token.var}</p>
                  {'light' in token && token.light ? (
                    <p className="text-[10px] text-muted-foreground">Light: {token.light} · Dark: {token.dark}</p>
                  ) : null}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Status Badges</h2>
        <div className="flex flex-wrap gap-2">
          {badgeStatuses.map((s) => (
            <StatusBadge key={s} status={s} />
          ))}
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Buttons</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Button>Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="destructive">Destructive</Button>
          <Button variant="outline">Outline</Button>
          <Button size="icon" variant="secondary"><Download className="h-4 w-4" /></Button>
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Chips</h2>
        <div className="flex flex-wrap gap-2">
          <Chip label="Evidence" variant="evidence" />
          <Chip label="Template" variant="template" />
          <Chip label="High Risk" variant="highRisk" />
          <Chip label="Email" variant="channel" />
          <Chip label="forecast_run_daily_002" variant="source" />
          <Chip label="Add" variant="add" />
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Tabs, Inputs, Textareas</h2>
        <Card>
          <CardContent className="space-y-4 pt-6">
            <Tabs defaultValue="tab1">
              <TabsList>
                <TabsTrigger value="tab1">Trace</TabsTrigger>
                <TabsTrigger value="tab2">Tool Calls</TabsTrigger>
                <TabsTrigger value="tab3">State</TabsTrigger>
              </TabsList>
              <TabsContent value="tab1"><p className="text-sm text-muted-foreground">Tab content example</p></TabsContent>
            </Tabs>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label>Text Input</Label>
                <Input placeholder="Search runs, cases…" />
              </div>
              <div className="space-y-2">
                <Label>Select</Label>
                <Select defaultValue="prod">
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="prod">Prod</SelectItem>
                    <SelectItem value="staging">Staging</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-2">
              <Label>Textarea</Label>
              <Textarea placeholder='{"case_id": "case_001"}' />
            </div>
          </CardContent>
        </Card>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Risk Badges</h2>
        <div className="flex flex-wrap gap-3">
          <Chip label="High Risk" variant="highRisk" />
          <Chip label="Medium Risk" variant="template" />
          <Chip label="Low Risk" variant="evidence" />
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">JsonViewer</h2>
        <JsonViewer data={sampleJson} maxHeight="max-h-40" />
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">Alerts / States</h2>
        <div className="space-y-3">
          <Alert variant="success" title="Success">All agents operational — test run completed.</Alert>
          <Alert variant="warning" title="Warning">Human review pending for case_001.</Alert>
          <Alert variant="error" title="Error">Backend unreachable — check API connection.</Alert>
          <Alert variant="info" title="Info">Agent 5 explains variance — does not recompute numbers.</Alert>
        </div>
      </section>
    </div>
  )
}
