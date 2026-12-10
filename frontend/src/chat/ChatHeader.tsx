import type { ReactNode } from 'react'
import type { Scope } from './adapter'
import { CutOffTooltip } from '@/components/ui/tooltip'
import { ThemeToggle } from '../shell/ThemeToggle'

type Props = { title: string; documentCount: number; scope?: Scope; children?: ReactNode }

/**
 * Above the chat: which conversation this is, and what it searches. `children` is the scope control, if any; the theme switch is last.
 * The title takes the spare width (`flex-1`, so its text never decides the wrap) and the switch sits beside it. Below `sm` the scope
 * control takes a full row of its own, after both, so the switch stays on the first row; from `sm` up the order is title, scope, switch.
 */
export function ChatHeader({ title, documentCount, scope, children }: Props) {
  return (
    <header className="flex shrink-0 flex-wrap items-center gap-3 border-b border-border px-4 py-2">
      <div className="min-w-0 flex-1">
        <CutOffTooltip label={title}>
          <h1 className="truncate text-sm font-semibold text-foreground">{title}</h1>
        </CutOffTooltip>
        <p className="text-xs text-muted-foreground">
        {scope?.length
          ? `Searching ${scope.map((c) => c.name).join(', ')}`
          : `Searching all ${documentCount} ${documentCount === 1 ? 'document' : 'documents'}`}
        </p>
      </div>
      {children && <div className="order-3 w-full sm:order-2 sm:w-auto">{children}</div>}
      <div className="order-2 shrink-0 sm:order-3">
        <ThemeToggle />
      </div>
    </header>
  )
}
