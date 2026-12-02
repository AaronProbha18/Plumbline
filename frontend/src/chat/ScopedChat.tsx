import { useState } from 'react'
import type { ConversationDetail } from '../conversations/api'
import { useCollections } from '../collections/useCollections'
import { ChatHeader } from './ChatHeader'
import { ChatPane } from './ChatPane'
import { ScopeMenu } from './ScopeMenu'

type Props = {
  title: string
  documentCount: number
  samples: boolean
  /** The saved chat being opened; its scope is the starting scope. Read on mount: change `key` to switch chats. */
  saved?: ConversationDetail
  onConversation: (id: string) => void
  onAnswer?: () => void
  onError?: () => void
}

/** Header plus chat, owning the chat's scope. Remounted (new `key`) for each chat, so a chat starts with its own scope. */
export function ScopedChat({ title, documentCount, samples, saved, onConversation, onAnswer, onError }: Props) {
  const [scope, setScope] = useState(saved?.scope ?? null)
  const { collections } = useCollections()
  return (
    <div className="flex h-full flex-col">
      <ChatHeader title={title} documentCount={documentCount} scope={scope}>
        <ScopeMenu collections={collections} scope={scope} onChange={setScope} />
      </ChatHeader>
      <div className="min-h-0 flex-1">
        <ChatPane
          samples={samples}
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
