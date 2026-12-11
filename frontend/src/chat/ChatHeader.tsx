import type { ReactNode } from 'react'
import type { Scope } from './adapter'
import { CutOffTooltip } from '@/components/ui/tooltip'
import { ThemeToggle } from '../shell/ThemeToggle'

type Props = { title: string; documentCount: number; scope?: Scope; children?: ReactNode }

/**
 * Above the chat: which conversation this is, and what it searches. `children` is the scope control, if any; the theme switch is last.
 * One row at every width: the title takes the spare width (`flex-1`, truncating), then the scope control, then the switch. Both controls
 * keep their size; the scope control is an icon below `sm`.
 */
export function ChatHeader({ title, documentCount, scope, children }: Props) {
  return (
    <header className="flex shrink-0 items-center gap-3 border-b border-border px-4 py-2">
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
      {children && <div className="shrink-0">{children}</div>}
      <div className="shrink-0">
        <ThemeToggle />
      </div>
    </header>
  )
}
