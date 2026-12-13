import type { ReactNode } from 'react'
import { ThemeToggle } from './ThemeToggle'

/**
 * The title bar every content page shares: full-width, bottom border, one `h1`, optional description and right-hand action, then the theme switch.
 * The title takes the spare width (`flex-1`, so its text never decides the wrap) and the switch sits beside it. Below `sm` the action takes a
 * full row of its own, after both, so the switch stays on the first row; from `sm` up the order is title, action, switch.
 */
export function PageHeader({ title, description, action }: { title: string; description?: ReactNode; action?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-center gap-4 border-b border-border px-4 pt-7 pb-5 md:px-10">
      <div className="min-w-60 flex-1">
        <h1 className="text-title font-semibold tracking-tight">{title}</h1>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {action && <div className="order-3 w-full sm:order-2 sm:w-auto">{action}</div>}
      <div className="order-2 shrink-0 sm:order-3">
        <ThemeToggle />
      </div>
    </header>
  )
}

/** The padding every content page shares under its header. */
export function PageBody({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`px-4 pt-6 pb-10 md:px-10 ${className}`.trim()}>{children}</div>
}
