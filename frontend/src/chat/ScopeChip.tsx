import { FolderIcon } from 'lucide-react'
import { useContext } from 'react'
import { ScopeContext } from './scopeContext'

/** The composer's reminder of what the next question searches; nothing for All documents. */
export function ScopeChip() {
  const scope = useContext(ScopeContext)
  if (!scope?.length) return null
  return (
    <p className="inline-flex items-center gap-1.5 self-start rounded-full bg-muted px-2.5 py-1 text-xs font-semibold text-muted-foreground">
      <FolderIcon aria-hidden="true" className="size-3" />
      Searching: {scope.map((c) => c.name).join(', ')}
    </p>
  )
}
