import { DataInspector, CodeBlockInspector } from '@/components/ui/DataInspector'

interface JsonViewerProps {
  data: unknown
  collapsed?: boolean
  maxHeight?: string
  title?: string
  defaultView?: 'json' | 'structured'
}

export function JsonViewer({ data, collapsed = false, maxHeight = 'max-h-96', title, defaultView }: JsonViewerProps) {
  return (
    <DataInspector
      data={data}
      collapsed={collapsed}
      maxHeight={maxHeight}
      title={title ?? 'JSON'}
      defaultView={defaultView}
    />
  )
}

export function CodeBlock({ value, className, title }: { value: string; className?: string; title?: string }) {
  return <CodeBlockInspector value={value} title={title ?? 'Payload'} className={className} />
}
