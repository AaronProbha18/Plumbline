import { useCallback, useEffect, useMemo, useState } from 'react'
import { holdDelete } from '../toast/holdDelete'
import { useToast } from '../toast/useToast'
import { type ConversationSummary, conversationUrl, listConversations, renameConversation } from './api'

/** The list fetch as data: the conversations, or null plus the message to show when it failed. */
export async function loadConversations(): Promise<{ conversations: ConversationSummary[] | null; message: string }> {
  try {
    return { conversations: await listConversations(), message: '' }
  } catch {
    return { conversations: null, message: "Couldn't load chats. Try again." }
  }
}

const RENAME_FAILURE = "Couldn't rename the chat. Try again."

/** Renames one chat; returns '' on success (404 = already gone) or the message to show. */
export async function renameOutcome(id: string, title: string): Promise<string> {
  try {
    const result = await renameConversation(id, title)
    return result.kind === 'invalid' ? 'A title needs 1 to 200 characters.' : ''
  } catch {
    return RENAME_FAILURE
  }
}

/** The saved chats: fetched on mount and after refresh() or a rename. */
export function useConversations() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [message, setMessage] = useState('')
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set()) // held deletes: filtered out, so Undo puts the chat back where it was
  const [version, setVersion] = useState(0)
  const refresh = useCallback(() => setVersion((v) => v + 1), [])
  const toast = useToast()

  useEffect(() => {
    let stale = false
    loadConversations().then((result) => {
      if (stale) return
      if (result.conversations) setConversations(result.conversations)
      setMessage(result.message)
    })
    return () => {
      stale = true
    }
  }, [version])

  // A failed load of the list is an error toast; `message` only ever holds that.
  useEffect(() => {
    if (message) toast.show({ variant: 'error', key: 'chats-load-failed', title: message.replace(/ Try again\.$/, ''), detail: 'Try again.' })
  }, [message, toast])

  async function rename(id: string, title: string) {
    const failure = await renameOutcome(id, title)
    if (!failure) {
      refresh()
      toast.show({ variant: 'success', title: `Renamed the chat to '${title}'` })
      return
    }
    const network = failure === RENAME_FAILURE // else the title was refused (422): retrying the same title would fail again
    toast.show({
      variant: 'error',
      key: `rename-failed:${id}`,
      title: "Couldn't rename the chat",
      detail: network ? 'Check the connection and try again.' : failure,
      actions: network ? [{ label: 'Try again', onClick: () => void rename(id, title) }] : undefined,
    })
  }

  /**
   * Hides a chat at once and deletes it after 10 s unless Undo is pressed. `onHide` and `onUnhide` run
   * with it, and may navigate (synchronously): the open chat moves away, and Undo returns to it.
   */
  function remove(chat: ConversationSummary, { onHide, onUnhide }: { onHide?: () => void; onUnhide?: () => void } = {}) {
    const id = chat.conversation_id
    const set = (hide: boolean) =>
      setHidden((h) => {
        const next = new Set(h)
        if (hide) next.add(id)
        else next.delete(id)
        return next
      })
    holdDelete({
      key: `chat:${id}`,
      url: conversationUrl(id),
      title: `Deleted '${chat.title}'`,
      failedTitle: `Couldn't delete '${chat.title}'`,
      hide: () => {
        set(true)
        onHide?.()
      },
      unhide: () => {
        set(false)
        onUnhide?.()
      },
    })
  }

  const visible = useMemo(() => conversations.filter((c) => !hidden.has(c.conversation_id)), [conversations, hidden])
  return { conversations: visible, refresh, rename, remove }
}
