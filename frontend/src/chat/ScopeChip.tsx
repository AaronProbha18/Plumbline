import { useContext } from 'react'
import { ScopeContext } from './scopeContext'

/** The composer's reminder of what the next question searches; nothing for All documents. */
export function ScopeChip() {
  const scope = useContext(ScopeContext)
  if (!scope?.length) return null
  return (
    <p className="self-start rounded-full bg-muted px-2.5 py-0.5 text-xs text-muted-foreground">
      Searching: {scope.map((c) => c.name).join(', ')}
    </p>
  )
}
