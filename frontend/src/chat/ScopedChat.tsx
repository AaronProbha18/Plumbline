import { useState } from 'react'
import type { ConversationDetail } from '../conversations/api'
import { ChatHeader } from './ChatHeader'
import { ChatPane } from './ChatPane'

type Props = {
  title: string
  documentCount: number
  samples: boolean
  /** The saved chat being opened; its scope is the starting scope. Read on mount: change `key` to switch chats. */
  saved?: ConversationDetail
  onConversation: (id: string) => void
  onAnswer?: () => void
}

/** Header plus chat, owning the chat's scope. Remounted (new `key`) for each chat, so a chat starts with its own scope. */
export function ScopedChat({ title, documentCount, samples, saved, onConversation, onAnswer }: Props) {
  const [scope] = useState(saved?.scope ?? null)
  return (
    <div className="flex h-full flex-col">
      <ChatHeader title={title} documentCount={documentCount} />
      <div className="min-h-0 flex-1">
        <ChatPane
          samples={samples}
          conversationId={saved?.conversation_id}
          turns={saved?.turns}
          scope={scope}
          onConversation={onConversation}
          onAnswer={onAnswer}
        />
      </div>
    </div>
  )
}
