import { useMemo, useState } from 'react'
import { AssistantRuntimeProvider, AuiConfig, Suggestions, useLocalRuntime } from '@assistant-ui/react'
import { Thread } from '@/components/assistant-ui/elements/thread.aui'
import type { Turn } from '@/conversations/api'
import { createChatAdapter, type Scope } from './adapter'
import { ScopeContext } from './scopeContext'
import { turnsToMessages } from './restore'
import type { StarterQuestion } from './starterQuestions'

const toSuggestions = (questions: StarterQuestion[]) =>
  AuiConfig({
    suggestions: Suggestions(questions.map((q) => ({ title: q.question, label: q.document_title, prompt: q.question }))),
  })

type ChatPaneProps = {
  /** Starter questions to suggest on the empty thread: the question, captioned with its document's title. */
  starterQuestions?: StarterQuestion[]
  /** The saved chat this pane shows, with its turns. Read on mount: change `key` to switch chats. */
  conversationId?: string
  turns?: Turn[]
  /** The collections to search; `null` or omitted is All documents. Read at each question. */
  scope?: Scope
  /** Called once, with the id the server gave a new chat after its first answer. Captured on mount. */
  onConversation?: (id: string) => void
  /** Called after every answer or refusal, once it is recorded. Captured on mount. */
  onAnswer?: () => void
  onError?: () => void // the answer ended in an error event
}

/** The chat. The runtime lives here, so remounting it (a new `key`) starts an empty thread. */
export function ChatPane({ starterQuestions = [], conversationId, turns, scope = null, onConversation, onAnswer, onError }: ChatPaneProps) {
  const [conversation] = useState({ id: conversationId, onId: onConversation, onAnswer, onError })
  const adapter = useMemo(() => createChatAdapter(conversation, scope), [conversation, scope])
  const initialMessages = useMemo(() => (turns ? turnsToMessages(turns) : undefined), [turns])
  const config = useMemo(() => toSuggestions(starterQuestions), [starterQuestions])
  const runtime = useLocalRuntime(adapter, { initialMessages })
  return (
    <AssistantRuntimeProvider runtime={runtime} config={config}>
      <ScopeContext.Provider value={scope}>
        <Thread />
      </ScopeContext.Provider>
    </AssistantRuntimeProvider>
  )
}
