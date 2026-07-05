import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { cn } from '@/lib/utils'

/** Bordered tab shell — consistent chrome for Trace, scenario pickers, etc. */
export function TabbedPanel({
  defaultValue,
  value,
  onValueChange,
  className,
  children,
}: {
  defaultValue?: string
  value?: string
  onValueChange?: (v: string) => void
  className?: string
  children: React.ReactNode
}) {
  return (
    <Tabs
      defaultValue={defaultValue}
      value={value}
      onValueChange={onValueChange}
      className={cn('overflow-hidden rounded-lg border border-border', className)}
    >
      {children}
    </Tabs>
  )
}

export function TabbedPanelList({ className, ...props }: React.ComponentProps<typeof TabsList>) {
  return (
    <TabsList
      className={cn(
        'h-auto w-full justify-start gap-1 rounded-none border-b border-border bg-muted/30 p-1',
        className,
      )}
      {...props}
    />
  )
}

export function TabbedPanelTrigger({ className, ...props }: React.ComponentProps<typeof TabsTrigger>) {
  return (
    <TabsTrigger
      className={cn(
        'rounded-md border border-transparent px-2 py-1.5 text-xs data-[state=active]:border-border data-[state=active]:bg-card data-[state=active]:shadow-sm',
        className,
      )}
      {...props}
    />
  )
}

export function TabbedPanelContent({ className, ...props }: React.ComponentProps<typeof TabsContent>) {
  return <TabsContent className={cn('m-0 border-0 p-3 focus-visible:outline-none', className)} {...props} />
}
