import { useState } from 'react'
import type { ConversationDetail } from '../conversations/api'
import { useHeldCollections } from '../collections/held'
import { useCollections } from '../collections/useCollections'
import { ChatHeader } from './ChatHeader'
import { ChatPane } from './ChatPane'
import { EmbeddingMismatchToast } from './EmbeddingMismatchToast'
import { ScopeMenu } from './ScopeMenu'
import type { EmbeddingStatus } from '../shell/health'

type Props = {
  title: string
  documentCount: number
  embeddingStatus?: EmbeddingStatus | null
  onDismissEmbedding?: () => void
  /** The saved chat being opened; its scope is the starting scope. Read on mount: change `key` to switch chats. */
  saved?: ConversationDetail
  onConversation: (id: string) => void
  onAnswer?: () => void
  onError?: () => void
}

/** Header plus chat, owning the chat's scope. Remounted (new `key`) for each chat, so a chat starts with its own scope. */
export function ScopedChat({ title, documentCount, embeddingStatus, onDismissEmbedding, saved, onConversation, onAnswer, onError }: Props) {
  const [scope, setScope] = useState(saved?.scope ?? null)
  const { collections } = useCollections()
  // A collection whose delete is held leaves the scope (All documents); Undo puts the selection back, unless the scope was changed meanwhile.
  const held = useHeldCollections()
  const [stashed, setStashed] = useState<typeof scope>(null)
  if (scope?.some((c) => held.has(c.id))) {
    setStashed(scope)
    setScope(null)
  } else if (stashed && !stashed.some((c) => held.has(c.id))) {
    if (!scope) setScope(stashed)
    setStashed(null)
  }
  return (
    <div className="flex h-full flex-col">
      <ChatHeader title={title} documentCount={documentCount} scope={scope}>
        <ScopeMenu collections={collections} totalDocuments={documentCount} scope={scope} onChange={setScope} />
      </ChatHeader>
      {embeddingStatus?.status === 'mismatch' && embeddingStatus.configured && (
        <EmbeddingMismatchToast
          indexed={embeddingStatus.indexed}
          configured={embeddingStatus.configured}
          onDismiss={onDismissEmbedding ?? (() => {})}
        />
      )}
      <div className="min-h-0 flex-1">
        <ChatPane
          hasDocuments={documentCount > 0}
          conversationId={saved?.conversation_id}
          turns={saved?.turns}
          scope={scope}
          onConversation={onConversation}
          onAnswer={onAnswer}
          onError={onError}
        />
      </div>
    </div>
  )
}
