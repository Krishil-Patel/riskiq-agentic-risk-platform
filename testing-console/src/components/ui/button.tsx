import { forwardRef, type ButtonHTMLAttributes } from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full border text-sm font-semibold transition-[transform,background-color,border-color,color,box-shadow] duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/60 focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:pointer-events-none disabled:opacity-50 active:translate-y-px',
  {
    variants: {
      variant: {
        default: 'border-primary/40 bg-primary text-primary-foreground shadow-[0_0_0_1px_color-mix(in_srgb,var(--color-primary)_20%,transparent),0_0_28px_color-mix(in_srgb,var(--color-primary)_24%,transparent)] hover:-translate-y-0.5 hover:bg-primary/90',
        secondary: 'border-border/80 bg-card/70 text-foreground shadow-[inset_0_1px_0_rgba(255,255,255,0.03)] hover:-translate-y-0.5 hover:bg-muted/50 hover:border-primary/30',
        outline: 'border-primary/30 bg-transparent text-primary hover:-translate-y-0.5 hover:bg-primary/12',
        ghost: 'border-transparent bg-transparent text-muted-foreground hover:-translate-y-0.5 hover:border-border/70 hover:bg-muted/50 hover:text-foreground',
        destructive: 'border-destructive/35 bg-destructive/90 text-white shadow-[0_0_20px_color-mix(in_srgb,var(--color-destructive)_20%,transparent)] hover:-translate-y-0.5 hover:bg-destructive',
      },
      size: {
        default: 'h-10 px-4 py-2',
        sm: 'h-8 px-3 text-xs',
        lg: 'h-11 px-6',
        icon: 'h-10 w-10',
      },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
)

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button'
    return <Comp className={cn(buttonVariants({ variant, size, className }))} ref={ref} {...props} />
  },
)
Button.displayName = 'Button'
