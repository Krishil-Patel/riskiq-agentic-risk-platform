import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'

const NODE_W = 220
const NODE_H = 72
const PAD_X = 24
const PAD_Y = 28
const ROW_GAP = 32
const PARALLEL_GAP = 28
const ARROW_BEND = 26
const CONNECTOR_STROKE = 1.6
const SINGLE_TRACK_W = NODE_W + PAD_X * 2
const CASE_TRACK_W = NODE_W * 2 + PARALLEL_GAP + PAD_X * 2
const SINGLE_RENDER_W = SINGLE_TRACK_W
const CASE_RENDER_W = CASE_TRACK_W
const CASE_LEFT_X = CASE_TRACK_W / 2 - (NODE_W + PARALLEL_GAP) / 2
const CASE_RIGHT_X = CASE_TRACK_W / 2 + (NODE_W + PARALLEL_GAP) / 2

const ROW1 = PAD_Y
const ROW2 = ROW1 + NODE_H + ROW_GAP
const ROW3 = ROW2 + NODE_H + ROW_GAP
const ROW4 = ROW3 + NODE_H + ROW_GAP
const ROW5 = ROW4 + NODE_H + ROW_GAP
const ROW6 = ROW5 + NODE_H + ROW_GAP
const TRACK_H = ROW6 + NODE_H + PAD_Y + 56
const CASE_ROW2 = ROW5
const CASE_ROW3 = ROW6
const BATCH_INGEST_Y = ROW1 + 20
const BATCH_EXEC_Y = ROW2 + 20
const BATCH_CHECKS_Y = ROW3 + 20
const BATCH_FAILED_Y = ROW4 - 32
const BATCH_AGENT_Y = ROW5 + 20
const BATCH_PROCESS_BOX_Y = BATCH_INGEST_Y - 18
const BATCH_PROCESS_BOX_H = BATCH_CHECKS_Y + NODE_H - BATCH_INGEST_Y + 36
const FEATURE_ANALYSIS_Y = ROW5 + 16
const MODEL_VALIDATION_Y = ROW6 + 10
const CASE_ACTIVITY_Y = ROW1 + 102
const CASE_SIGNAL_Y = ROW2 + 102
const CASE_CREATED_Y = ROW3 + 102
const WORKFLOW_COORD_Y = CASE_ROW2 + 82
const CASE_PARALLEL_Y = CASE_ROW3 + 80
const FEATURE_BUILD_Y = ROW1 + 34
const FEATURE_PUBLICATION_Y = ROW2 + 34
const FEATURE_REVIEW_Y = ROW3 + 34
const COMM_COMPLETED_Y = ROW1 + 42
const COMM_APPROVED_Y = ROW2 + 8
const COMM_TEMPLATE_Y = ROW3 + 8
const FORECAST_RUN_Y = ROW1 + 34
const FORECAST_ACTUALS_Y = ROW2 + 34
const FORECAST_CONTEXT_Y = ROW3 + 34

type LaneNode = {
  cx: number
  y: number
  label: string
  kind?: 'process' | 'database' | 'agent'
  fill?: string
  stroke?: string
  dashed?: boolean
  textClassName?: string
}

type LaneConnector = {
  d: string
  dashed?: boolean
}

type LaneAnnotation = {
  x: number
  y: number
  width: number
  height: number
  label: string
}

type LaneGroupBox = {
  x: number
  y: number
  width: number
  height: number
  label: string
}

type LaneSpec = {
  title: string
  viewBoxW: number
  renderW: number
  bordered?: boolean
  offsetTop?: number
  nodes: LaneNode[]
  connectors: LaneConnector[]
  annotation?: LaneAnnotation
  groupBox?: LaneGroupBox
}

const ARROW_MARKER = {
  w: 4,
  h: 4,
  refX: 3.8,
  refY: 2,
} as const

const PROCESS_NODE_FILL = 'color-mix(in srgb, var(--color-card) 86%, black 14%)'
const PROCESS_NODE_STROKE = 'color-mix(in srgb, var(--color-border) 72%, black 28%)'
const DATABASE_NODE_FILL = 'color-mix(in srgb, #0f766e 18%, var(--color-card) 82%)'
const DATABASE_NODE_STROKE = '#0f766e'
const AGENT_NODE_FILL = 'color-mix(in srgb, var(--color-card) 92%, black 8%)'
const AGENT_NODE_STROKE = 'color-mix(in srgb, var(--color-primary) 45%, var(--color-border) 55%)'

function splitLabel(label: string): string[] {
  const words = label.split(' ')
  if (words.length <= 1) return [label]
  if (label.length <= 18) return [label]

  let bestSplit = 1
  let bestScore = Number.POSITIVE_INFINITY

  for (let i = 1; i < words.length; i += 1) {
    const left = words.slice(0, i).join(' ')
    const right = words.slice(i).join(' ')
    const imbalance = Math.abs(left.length - right.length)
    const overflowPenalty = Math.max(0, left.length - 18) + Math.max(0, right.length - 18)
    const score = imbalance + overflowPenalty * 3

    if (score < bestScore) {
      bestScore = score
      bestSplit = i
    }
  }

  return [words.slice(0, bestSplit).join(' '), words.slice(bestSplit).join(' ')]
}

function nodeTone(kind: LaneNode['kind']) {
  if (kind === 'database') {
    return { fill: DATABASE_NODE_FILL, stroke: DATABASE_NODE_STROKE }
  }
  if (kind === 'agent') {
    return { fill: AGENT_NODE_FILL, stroke: AGENT_NODE_STROKE }
  }
  return { fill: PROCESS_NODE_FILL, stroke: PROCESS_NODE_STROKE }
}

function FlowNode({ cx, y, label, kind = 'process', fill, stroke, dashed, textClassName }: LaneNode) {
  const x = cx - NODE_W / 2
  const lines = splitLabel(label)
  const baseTone = nodeTone(kind)
  const tone = {
    fill: fill ?? baseTone.fill,
    stroke: stroke ?? baseTone.stroke,
  }

  return (
    <g>
      <rect
        x={x}
        y={y}
        width={NODE_W}
        height={NODE_H}
        rx={12}
        fill={tone.fill}
        stroke={tone.stroke}
        strokeWidth={CONNECTOR_STROKE}
        strokeDasharray={dashed ? '6 5' : undefined}
      />
      <text
        x={cx}
        y={y + (lines.length > 1 ? 26 : 44)}
        textAnchor="middle"
        className={cn('fill-foreground text-[15px] font-bold', textClassName)}
      >
        {lines.map((line, index) => (
          <tspan key={`${label}-${index}`} x={cx} dy={index === 0 ? 0 : 19}>
            {line}
          </tspan>
        ))}
      </text>
    </g>
  )
}

function ArrowHead({ id }: { id: string }) {
  const { w, h, refX, refY } = ARROW_MARKER
  return (
    <marker
      id={id}
      markerWidth={w}
      markerHeight={h}
      refX={refX}
      refY={refY}
      orient="auto"
      markerUnits="userSpaceOnUse"
    >
      <polygon points={`0 0, ${w} ${refY}, 0 ${h}`} fill="var(--color-muted-foreground)" />
    </marker>
  )
}

function FlowConnector({ d, dashed, markerId }: LaneConnector & { markerId: string }) {
  return (
    <path
      d={d}
      fill="none"
      stroke="var(--color-muted-foreground)"
      strokeOpacity={0.92}
      strokeWidth={CONNECTOR_STROKE}
      strokeDasharray={dashed ? '6 5' : undefined}
      markerEnd={`url(#${markerId})`}
    />
  )
}

function Annotation({ x, y, width, height, label }: LaneAnnotation) {
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        rx={8}
        fill="var(--color-card)"
        stroke="var(--color-border)"
        strokeWidth={1}
      />
      <text
        x={x + width / 2}
        y={y + 13}
        textAnchor="middle"
        fill="var(--color-muted-foreground)"
        stroke="var(--color-card)"
        strokeWidth={2}
        paintOrder="stroke fill"
        className="text-[8px] font-semibold uppercase"
      >
        {label}
      </text>
    </g>
  )
}

function GroupBox({ x, y, width, height, label }: LaneGroupBox) {
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        rx={14}
        fill="none"
        stroke="var(--color-primary)"
        strokeOpacity={0.85}
        strokeWidth={1.4}
        strokeDasharray="7 6"
      />
      <rect
        x={x + 12}
        y={y - 12}
        width={112}
        height={22}
        rx={6}
        fill="var(--color-card)"
        stroke="var(--color-primary)"
        strokeOpacity={0.85}
        strokeWidth={1}
      />
      <text
        x={x + 68}
        y={y + 3}
        textAnchor="middle"
        fill="var(--color-primary)"
        className="text-[10px] font-semibold uppercase tracking-[0.16em]"
      >
        {label}
      </text>
    </g>
  )
}

function verticalPath(cx: number, fromY: number, toY: number) {
  return `M ${cx} ${fromY} L ${cx} ${toY}`
}

function curvedPath(fromX: number, fromY: number, toX: number, toY: number) {
  return `M ${fromX} ${fromY} C ${fromX} ${fromY + ARROW_BEND}, ${toX} ${toY - ARROW_BEND}, ${toX} ${toY}`
}

function StageTrack({
  markerId,
  spec,
}: {
  markerId: string
  spec: LaneSpec
}) {
  return (
    <svg
      viewBox={`0 0 ${spec.viewBoxW} ${TRACK_H}`}
      preserveAspectRatio="xMidYMid meet"
      className="block h-full w-full"
      style={{
        marginTop: spec.offsetTop ? `${spec.offsetTop}px` : undefined,
        maxWidth: `${spec.renderW}px`,
      }}
      aria-hidden
    >
      <defs>
        <ArrowHead id={markerId} />
      </defs>

      {spec.connectors.map((connector, index) => (
        <FlowConnector key={`${markerId}-connector-${index}`} markerId={markerId} {...connector} />
      ))}

      {spec.groupBox ? <GroupBox {...spec.groupBox} /> : null}

      {spec.annotation ? <Annotation {...spec.annotation} /> : null}

      {spec.nodes.map((node) => (
        <FlowNode key={`${markerId}-${node.label}`} {...node} />
      ))}
    </svg>
  )
}

const singleCenter = SINGLE_TRACK_W / 2
const caseCenter = CASE_TRACK_W / 2

const laneSpecs: LaneSpec[] = [
  {
    title: '1. Batch Health',
    viewBoxW: SINGLE_TRACK_W,
    renderW: SINGLE_RENDER_W,
    bordered: true,
    offsetTop: 36,
    groupBox: {
      x: PAD_X - 4,
      y: BATCH_PROCESS_BOX_Y,
      width: NODE_W + 8,
      height: BATCH_PROCESS_BOX_H,
      label: 'Batch Process',
    },
    connectors: [
      { d: verticalPath(singleCenter, BATCH_INGEST_Y + NODE_H, BATCH_EXEC_Y) },
      { d: verticalPath(singleCenter, BATCH_EXEC_Y + NODE_H, BATCH_CHECKS_Y) },
      { d: verticalPath(singleCenter, BATCH_PROCESS_BOX_Y + BATCH_PROCESS_BOX_H, BATCH_AGENT_Y) },
    ],
    nodes: [
      { cx: singleCenter, y: BATCH_INGEST_Y, label: 'Data Ingestion' },
      { cx: singleCenter, y: BATCH_EXEC_Y, label: 'Schema Validation + Standardization' },
      { cx: singleCenter, y: BATCH_CHECKS_Y, label: 'Data Enrichment + Data Curation' },
      {
        cx: singleCenter,
        y: BATCH_AGENT_Y,
        label: 'Batch Control',
        kind: 'agent',
        fill: 'color-mix(in srgb, #22d3ee 14%, transparent)',
        stroke: '#22d3ee',
      },
    ],
  },
  {
    title: '2. Feature & Model Lifecycle',
    viewBoxW: SINGLE_TRACK_W,
    renderW: SINGLE_RENDER_W,
    bordered: true,
    connectors: [
      { d: verticalPath(singleCenter, FEATURE_BUILD_Y + NODE_H, FEATURE_PUBLICATION_Y) },
      { d: verticalPath(singleCenter, FEATURE_PUBLICATION_Y + NODE_H, FEATURE_REVIEW_Y) },
      { d: verticalPath(singleCenter, FEATURE_REVIEW_Y + NODE_H, FEATURE_ANALYSIS_Y) },
      { d: verticalPath(singleCenter, FEATURE_ANALYSIS_Y + NODE_H, MODEL_VALIDATION_Y) },
    ],
    nodes: [
      { cx: singleCenter, y: FEATURE_BUILD_Y, label: 'Feature Selection' },
      { cx: singleCenter, y: FEATURE_PUBLICATION_Y, label: 'Feature Creation' },
      { cx: singleCenter, y: FEATURE_REVIEW_Y, label: 'Feature Transformation' },
      {
        cx: singleCenter,
        y: FEATURE_ANALYSIS_Y,
        label: 'Feature Analysis',
        kind: 'agent',
        fill: 'color-mix(in srgb, #34d399 14%, transparent)',
        stroke: '#34d399',
      },
      {
        cx: singleCenter,
        y: MODEL_VALIDATION_Y,
        label: 'Model Validation',
        kind: 'agent',
        fill: 'color-mix(in srgb, #fbbf24 14%, transparent)',
        stroke: '#fbbf24',
      },
    ],
  },
  {
    title: '3. Case Investigation',
    viewBoxW: CASE_TRACK_W,
    renderW: CASE_RENDER_W,
    bordered: true,
    offsetTop: 36,
    annotation: {
      x: caseCenter - 34,
      y: WORKFLOW_COORD_Y + NODE_H + (CASE_PARALLEL_Y - (WORKFLOW_COORD_Y + NODE_H)) / 2 - 10,
      width: 68,
      height: 20,
      label: 'Parallel',
    },
    connectors: [
      { d: verticalPath(caseCenter, CASE_ACTIVITY_Y + NODE_H, CASE_SIGNAL_Y) },
      { d: verticalPath(caseCenter, CASE_SIGNAL_Y + NODE_H, CASE_CREATED_Y) },
      { d: verticalPath(caseCenter, CASE_CREATED_Y + NODE_H, WORKFLOW_COORD_Y) },
      { d: curvedPath(caseCenter, WORKFLOW_COORD_Y + NODE_H, CASE_LEFT_X, CASE_PARALLEL_Y) },
      { d: curvedPath(caseCenter, WORKFLOW_COORD_Y + NODE_H, CASE_RIGHT_X, CASE_PARALLEL_Y) },
    ],
    nodes: [
      { cx: caseCenter, y: CASE_ACTIVITY_Y, label: 'Batch ML Scoring', textClassName: 'text-[20px] font-bold' },
      { cx: caseCenter, y: CASE_SIGNAL_Y, label: 'Threshold Evaluation', textClassName: 'text-[20px] font-bold' },
      { cx: caseCenter, y: CASE_CREATED_Y, label: 'Case Creation', textClassName: 'text-[20px] font-bold' },
      {
        cx: caseCenter,
        y: WORKFLOW_COORD_Y,
        label: 'Workflow Coordination',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-workflow) 14%, transparent)',
        stroke: 'var(--color-agent-workflow)',
        dashed: true,
        textClassName: 'text-[20px] bold',
      },
      {
        cx: CASE_LEFT_X,
        y: CASE_PARALLEL_Y,
        label: 'Fraud Analysis',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-fraud) 14%, transparent)',
        stroke: 'var(--color-agent-fraud)',
        textClassName: 'text-[20px] font-bold',
      },
      {
        cx: CASE_RIGHT_X,
        y: CASE_PARALLEL_Y,
        label: 'Anomaly Analysis',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-anomaly) 14%, transparent)',
        stroke: 'var(--color-agent-anomaly)',
        textClassName: 'text-[20px] font-bold',
      },
    ],
  },
  {
    title: '4. Customer Communication',
    viewBoxW: SINGLE_TRACK_W,
    renderW: SINGLE_RENDER_W,
    bordered: true,
    offsetTop: 18,
    connectors: [
      { d: verticalPath(singleCenter, COMM_APPROVED_Y + NODE_H, COMM_TEMPLATE_Y), dashed: true },
      { d: verticalPath(singleCenter, COMM_TEMPLATE_Y + NODE_H, ROW5), dashed: true },
    ],
    nodes: [
      { cx: singleCenter, y: COMM_APPROVED_Y, label: 'Human Review' },
      { cx: singleCenter, y: COMM_TEMPLATE_Y, label: 'Policy Context' },
      {
        cx: singleCenter,
        y: ROW5,
        label: 'Customer Communication',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-comm) 14%, transparent)',
        stroke: 'var(--color-agent-comm)',
        dashed: true,
      },
    ],
  },
  {
    title: '5. Forecast & Reporting',
    viewBoxW: SINGLE_TRACK_W,
    renderW: SINGLE_RENDER_W,
    offsetTop: 18,
    connectors: [
      { d: verticalPath(singleCenter, FORECAST_RUN_Y + NODE_H, FORECAST_ACTUALS_Y) },
      { d: verticalPath(singleCenter, FORECAST_ACTUALS_Y + NODE_H, FORECAST_CONTEXT_Y) },
      { d: verticalPath(singleCenter, FORECAST_CONTEXT_Y + NODE_H, ROW5) },
      { d: verticalPath(singleCenter, ROW5 + NODE_H, ROW6), dashed: true },
    ],
    nodes: [
      { cx: singleCenter, y: FORECAST_RUN_Y, label: 'Forecast Run' },
      { cx: singleCenter, y: FORECAST_ACTUALS_Y, label: 'Actuals Review' },
      { cx: singleCenter, y: FORECAST_CONTEXT_Y, label: 'Forecast Context' },
      {
        cx: singleCenter,
        y: ROW5,
        label: 'Forecast Explanation',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-forecast) 14%, transparent)',
        stroke: 'var(--color-agent-forecast)',
      },
      {
        cx: singleCenter,
        y: ROW6,
        label: 'Reporting',
        kind: 'agent',
        fill: 'color-mix(in srgb, var(--color-agent-reporting) 14%, transparent)',
        stroke: 'var(--color-agent-reporting)',
        dashed: true,
      },
    ],
  },
]

function TrackColumn({
  title,
  bordered,
  children,
}: {
  title: string
  bordered?: boolean
  children: React.ReactNode
}) {
  return (
    <div
      className={cn(
        'flex min-w-0 flex-col items-center px-4 py-3',
        bordered && 'border-r border-dashed border-border',
      )}
    >
      <p className="mb-4 w-full text-center text-sm font-semibold uppercase tracking-[0.14em] text-muted-foreground">
        {title}
      </p>
      <div className="flex w-full flex-1 items-start justify-center">{children}</div>
    </div>
  )
}

export function AgentFlowOverview({ className }: { className?: string }) {
  return (
    <Card className={cn('panel-reveal stagger-4 flex flex-col overflow-hidden rounded-[1.35rem] border-border/80 shadow-none', className)}>
      <CardHeader className="space-y-1 pb-3">
        <CardTitle className="text-xl">Agent Flow Overview</CardTitle>
        <p className="text-sm leading-relaxed text-muted-foreground">
          Five operating stages across batch health, model readiness, investigation, communication, and reporting.
        </p>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col gap-2 pb-2 pt-0">
        <div className="mb-4 rounded-[1.2rem] border border-border/80 bg-muted/16 px-5 py-5">
          <div className="flex flex-col items-center gap-4 text-center">
            <div className="flex flex-wrap items-center justify-center gap-3">
              <div className="relative top-[1.75rem] flex items-center gap-3">
                <div className="rounded-[0.95rem] border px-4 py-3 text-sm font-semibold text-cyan-300" style={{ background: 'color-mix(in srgb, #22d3ee 10%, var(--color-card) 90%)', borderColor: '#22d3ee' }}>
                  Batch Process
                </div>
                <div className="text-muted-foreground">→</div>
                <div className="rounded-[0.95rem] border px-4 py-3 text-sm font-semibold text-emerald-300" style={{ background: 'color-mix(in srgb, #34d399 10%, var(--color-card) 90%)', borderColor: '#34d399' }}>
                  Feature &amp; Model Lifecycle
                </div>
              </div>
              <div className="text-muted-foreground">↗</div>
              <div className="rounded-[0.95rem] border px-4 py-3 text-sm font-semibold text-agent-workflow" style={{ background: 'color-mix(in srgb, var(--color-agent-workflow) 12%, var(--color-card) 88%)', borderColor: 'var(--color-agent-workflow)' }}>
                Case Investigation
              </div>
              <div className="text-muted-foreground">→</div>
              <div className="rounded-[0.95rem] border px-4 py-3 text-sm font-semibold text-agent-comm" style={{ background: 'color-mix(in srgb, var(--color-agent-comm) 12%, var(--color-card) 88%)', borderColor: 'var(--color-agent-comm)' }}>
                Customer Communication
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-center gap-3">
              <div className="h-px w-14 bg-transparent" />
              <div className="h-px w-14 bg-transparent" />
              <div className="h-px w-14 bg-transparent" />
              <div className="relative right-6 text-muted-foreground">↘</div>
              <div className="relative right-6 rounded-[0.95rem] border px-4 py-3 text-sm font-semibold text-agent-forecast" style={{ background: 'color-mix(in srgb, var(--color-agent-forecast) 12%, var(--color-card) 88%)', borderColor: 'var(--color-agent-forecast)' }}>
                Forecast &amp; Reporting
              </div>
            </div>
          </div>
        </div>

        <div className="relative">
          <div
            className="grid flex-1 gap-px rounded-[1.35rem] border border-border/80 bg-border/70"
            style={{ gridTemplateColumns: '0.95fr 0.95fr 1.35fr 0.95fr 0.95fr' }}
            role="img"
            aria-label="Agent flow diagram"
          >
            {laneSpecs.map((spec, index) => (
              <div key={spec.title} className={cn('bg-muted/18', index === laneSpecs.length - 1 && 'border-r-0')}>
                <TrackColumn title={spec.title} bordered={spec.bordered}>
                  <StageTrack markerId={`dashboard-flow-${index + 1}`} spec={spec} />
                </TrackColumn>
              </div>
            ))}
          </div>

          <div className="pointer-events-none absolute inset-x-3 bottom-12 top-[61%] rounded-[1.1rem] border-2 border-primary/70 bg-primary/[0.03]">
            <div className="absolute left-0 top-1/2 -translate-x-1/2 -translate-y-1/2 -rotate-90 rounded-full border border-primary/70 bg-card px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-primary">
              Implemented In App
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-sm text-muted-foreground">
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-5 rounded-sm border" style={{ background: PROCESS_NODE_FILL, borderColor: PROCESS_NODE_STROKE }} />
            Process / use case
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-5 rounded-sm border" style={{ background: AGENT_NODE_FILL, borderColor: AGENT_NODE_STROKE }} />
            Implemented agent component
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="inline-block h-px w-6 bg-current" />
            Primary flow
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span
              className="inline-block h-px w-6"
              style={{
                backgroundImage:
                  'repeating-linear-gradient(90deg, currentColor 0 6px, transparent 6px 10px)',
              }}
            />
            Conditional / downstream
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-5 rounded-sm border-2 border-primary/70 bg-primary/[0.03]" />
            Implemented scope
          </span>
        </div>
      </CardContent>
    </Card>
  )
}
