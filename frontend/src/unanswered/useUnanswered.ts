import { useCallback, useEffect, useState } from 'react'
import { dismissUnanswered, listUnanswered, restoreUnanswered, type Range, type UnansweredItem } from './api'

/** The list fetch as data: the groups, or null plus the message to show when it failed. */
export async function loadUnanswered(days: Range, dismissed = false): Promise<{ items: UnansweredItem[] | null; message: string }> {
  try {
    return { items: await listUnanswered(days, dismissed), message: '' }
  } catch {
    return { items: null, message: "Couldn't load unanswered questions. Try again." }
  }
}

/** A dismiss or restore call as a message to show: empty on success, generic on any failure. */
export async function changeUnanswered(call: () => Promise<void>): Promise<string> {
  try {
    await call()
    return ''
  } catch {
    return "Couldn't update that question. Try again."
  }
}

/** The unanswered groups for a range (dismissed or not): fetched on mount, when an argument changes and after refresh(). */
export function useUnanswered(days: Range, dismissed = false) {
  const [items, setItems] = useState<UnansweredItem[]>([])
  const [message, setMessage] = useState('')
  const [version, setVersion] = useState(0)
  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let stale = false
    loadUnanswered(days, dismissed).then((result) => {
      if (stale) return
      if (result.items) setItems(result.items)
      setMessage(result.message)
    })
    return () => {
      stale = true
    }
  }, [days, dismissed, version])

  const change = useCallback(
    async (call: () => Promise<void>) => {
      const failed = await changeUnanswered(call)
      setMessage(failed)
      if (!failed) refresh()
      return !failed
    },
    [refresh],
  )
  const dismiss = useCallback((...args: Parameters<typeof dismissUnanswered>) => change(() => dismissUnanswered(...args)), [change])
  const restore = useCallback((id: string) => change(() => restoreUnanswered(id)), [change])

  return { items, message, refresh, dismiss, restore }
}
