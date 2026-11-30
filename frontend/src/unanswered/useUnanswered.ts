import { useCallback, useEffect, useState } from 'react'
import { dismissUnanswered, listUnanswered, recheckUnanswered, restoreUnanswered, type RecheckResult, type Range, type UnansweredCounts, type UnansweredItem } from './api'

const NO_COUNTS: UnansweredCounts = { open: 0, dismissed: 0 }

/** The list fetch as data: the groups and tab counts, or null items plus the message to show when it failed. */
export async function loadUnanswered(
  days: Range,
  dismissed = false,
): Promise<{ items: UnansweredItem[] | null; counts: UnansweredCounts; message: string }> {
  try {
    return { ...(await listUnanswered(days, dismissed)), message: '' }
  } catch {
    return { items: null, counts: NO_COUNTS, message: "Couldn't load unanswered questions. Try again." }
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

/** A re-check as data: the result, or null when it failed (the row shows the error). */
export async function runRecheck(id: string, signal?: AbortSignal): Promise<RecheckResult | null> {
  try {
    return await recheckUnanswered(id, signal)
  } catch {
    return null
  }
}

/** The unanswered groups for a range (dismissed or not): fetched on mount, when an argument changes and after refresh(). */
export function useUnanswered(days: Range, dismissed = false) {
  const [items, setItems] = useState<UnansweredItem[]>([])
  const [counts, setCounts] = useState(NO_COUNTS)
  const [message, setMessage] = useState('')
  const [version, setVersion] = useState(0)
  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let stale = false
    loadUnanswered(days, dismissed).then((result) => {
      if (stale) return
      if (result.items) {
        setItems(result.items)
        setCounts(result.counts)
      }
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

  /** Re-check one group, then reload the list (a resolved row leaves, a refused one loses its mark). Null on failure. */
  const recheck = useCallback(
    async (id: string, signal?: AbortSignal) => {
      const result = await runRecheck(id, signal)
      if (result) refresh()
      return result
    },
    [refresh],
  )

  return { items, counts, message, refresh, dismiss, restore, recheck }
}
