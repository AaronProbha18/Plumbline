import { useMemo, useState, useSyncExternalStore } from 'react'
import { AssistantRuntimeProvider, AuiConfig, Suggestions, useLocalRuntime } from '@assistant-ui/react'
import { Thread } from '@/components/assistant-ui/elements/thread.aui'
import type { Turn } from '@/conversations/api'
import { createChatAdapter, type Scope } from './adapter'
import { ScopeContext } from './scopeContext'
import { turnsToMessages } from './restore'
import type { StarterQuestion } from './starterQuestions'
import { useStarterQuestions } from './useStarterQuestions'

const toSuggestions = (questions: StarterQuestion[]) =>
  AuiConfig({
    suggestions: Suggestions(questions.map((q) => ({ title: q.question, label: q.document_title, prompt: q.question }))),
  })

type ChatPaneProps = {
  /** Whether any document is indexed; starter questions are refetched only then. */
  hasDocuments?: boolean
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
export function ChatPane({ hasDocuments = false, conversationId, turns, scope = null, onConversation, onAnswer, onError }: ChatPaneProps) {
  const [conversation] = useState({ id: conversationId, onId: onConversation, onAnswer, onError })
  const adapter = useMemo(() => createChatAdapter(conversation, scope), [conversation, scope])
  const initialMessages = useMemo(() => (turns ? turnsToMessages(turns) : undefined), [turns])
  const runtime = useLocalRuntime(adapter, { initialMessages })
  const empty = useSyncExternalStore(
    (notify) => runtime.thread.subscribe(notify),
    () => runtime.thread.getState().messages.length === 0,
    () => true, // server render: no thread yet
  )
  const starterQuestions = useStarterQuestions(scope, { empty, hasDocuments })
  const config = useMemo(() => toSuggestions(starterQuestions), [starterQuestions])
  return (
    <AssistantRuntimeProvider runtime={runtime} config={config}>
      <ScopeContext.Provider value={scope}>
        <Thread hasDocuments={hasDocuments} />
      </ScopeContext.Provider>
    </AssistantRuntimeProvider>
  )
}
