import type { ChatModelAdapter } from '@assistant-ui/react'
import { parseSse } from './sse'

/** A live or restored citation has `id` and `text`; one restored without a passage (saved before
 *  passages were kept, or its document was deleted) has them null. Restored ones also carry `indexed`. */
export type Citation = {
  id?: string | null
  document_id: string
  title: string
  locator: string
  text?: string | null
  indexed?: boolean
}

/** The collections a chat searches, copied at answer time; `null` is All documents. */
export type Scope = { id: string; name: string }[] | null

/** The conversation a chat belongs to: sent with each question, learned from the first `done`. */
export type ConversationRef = { id?: string; onId?: (id: string) => void; onAnswer?: () => void; onError?: () => void }

/** Streams POST /chat (wire format: design.md D8) into assistant-ui. */
export const createChatAdapter = (conversation: ConversationRef = {}, scope: Scope = null): ChatModelAdapter => ({
  async *run({ messages, abortSignal, runConfig }) {
    // "Search all documents instead" asks once with All documents; the chat's scope stays as it is.
    const asked = runConfig?.custom?.searchAll ? null : scope
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: abortSignal,
      body: JSON.stringify({
        messages: messages.map((m) => ({
          role: m.role,
          content: m.content.map((p) => (p.type === 'text' ? p.text : '')).join(''),
        })),
        ...(conversation.id && { conversation_id: conversation.id }),
        ...(asked?.length && { scope: asked.map((c) => c.id) }),
      }),
    })
    if (!response.ok || !response.body) throw new Error(`chat request failed (${response.status})`)

    let text = ''
    let citations: Citation[] = []
    let abstained = false
    let scopeEmpty = false
    let answerId: string | undefined
    for await (const { event, data } of parseSse(response.body)) {
      if (event === 'delta') text += data.text
      else if (event === 'citations') citations = data.citations
      else if (event === 'abstain') {
        text = data.message
        abstained = true
      } else if (event === 'scope_empty') {
        text = data.message
        scopeEmpty = true
      } else if (event === 'error') {
        conversation.onError?.()
        throw new Error(data.message)
      } else if (event === 'done') {
        answerId = data.answer_id ?? undefined
        conversation.onAnswer?.()
        if (data.conversation_id && data.conversation_id !== conversation.id) {
          conversation.id = data.conversation_id
          conversation.onId?.(data.conversation_id)
        }
        break
      }
      yield { content: [{ type: 'text', text }], metadata: { custom: { citations, abstained, scopeEmpty, scope: asked } } }
    }
    // Last update carries the id the feedback controls need; error paths never reach it.
    yield { content: [{ type: 'text', text }], metadata: { custom: { citations, abstained, scopeEmpty, scope: asked, answerId } } }
  },
})
