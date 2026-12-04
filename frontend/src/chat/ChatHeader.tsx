import type { ReactNode } from 'react'
import type { Scope } from './adapter'

type Props = { title: string; documentCount: number; scope?: Scope; children?: ReactNode }

/** Above the chat: which conversation this is, and what it searches. `children` is the scope control, if any. */
export function ChatHeader({ title, documentCount, scope, children }: Props) {
  return (
    <header className="flex shrink-0 flex-wrap items-center gap-3 border-b border-border px-4 py-2">
      <div className="min-w-0 grow">
        <h1 className="truncate text-sm font-semibold text-foreground">{title}</h1>
        <p className="text-xs text-muted-foreground">
        {scope?.length
          ? `Searching ${scope.map((c) => c.name).join(', ')}`
          : `Searching all ${documentCount} ${documentCount === 1 ? 'document' : 'documents'}`}
        </p>
      </div>
      {children}
    </header>
  )
}
