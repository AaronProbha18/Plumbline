import { useAui, useAuiState } from '@assistant-ui/react'
import { FolderIcon, SearchIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { Scope } from './adapter'

/** The question that produced this assistant message: the user message just before it. */
const questionBefore = (s: Parameters<Parameters<typeof useAuiState>[0]>[0]) =>
  s.thread.messages[s.message.index - 1]?.content.map((p) => (p.type === 'text' ? p.text : '')).join('') ?? ''

/** Under an answer: what was searched, and on a refusal or an empty scope, a way to search all documents. */
export function ScopeNote() {
  const aui = useAui()
  const scope = useAuiState((s) => s.message.metadata.custom?.scope as Scope | undefined)
  const refused = useAuiState((s) => s.message.metadata.custom?.abstained === true)
  const scopeEmpty = useAuiState((s) => s.message.metadata.custom?.scopeEmpty === true)
  const question = useAuiState(questionBefore)
  if (!scope?.length) return null
  return (
    <div className="mt-2 flex flex-wrap items-center gap-x-3 text-sm text-muted-foreground">
      {!scopeEmpty && <p className="flex items-center gap-1.5 text-xs"><FolderIcon aria-hidden="true" className="size-3.5" />Searched: {scope.map((c) => c.name).join(', ')}</p>}
      {(refused || scopeEmpty) && (
        // A new turn for this request only: the chat's own scope is left as it is.
        <Button
          variant="outline"
          size="sm"
          onClick={() =>
            aui.thread().append({ role: 'user', content: [{ type: 'text', text: question }], runConfig: { custom: { searchAll: true } } })
          }
        >
          <SearchIcon aria-hidden="true" />
          Search all documents instead
        </Button>
      )}
    </div>
  )
}
