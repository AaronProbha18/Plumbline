import { useState } from 'react'
import type { ConversationDetail } from '../conversations/api'
import { useCollections } from '../collections/useCollections'
import { ChatHeader } from './ChatHeader'
import { ChatPane } from './ChatPane'
import { EmbeddingMismatchBanner } from './EmbeddingMismatchBanner'
import { ScopeMenu } from './ScopeMenu'
import type { EmbeddingStatus } from '../shell/health'

type Props = {
  title: string
  documentCount: number
  embeddingStatus?: EmbeddingStatus | null
  /** The saved chat being opened; its scope is the starting scope. Read on mount: change `key` to switch chats. */
  saved?: ConversationDetail
  onConversation: (id: string) => void
  onAnswer?: () => void
  onError?: () => void
}

/** Header plus chat, owning the chat's scope. Remounted (new `key`) for each chat, so a chat starts with its own scope. */
export function ScopedChat({ title, documentCount, embeddingStatus, saved, onConversation, onAnswer, onError }: Props) {
  const [scope, setScope] = useState(saved?.scope ?? null)
  const { collections } = useCollections()
  return (
    <div className="flex h-full flex-col">
      <ChatHeader title={title} documentCount={documentCount} scope={scope}>
        <ScopeMenu collections={collections} scope={scope} onChange={setScope} />
      </ChatHeader>
      {embeddingStatus?.status === 'mismatch' && embeddingStatus.configured && (
        <EmbeddingMismatchBanner indexed={embeddingStatus.indexed} configured={embeddingStatus.configured} />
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
