import { useEffect, useState } from 'react'
import { toasts } from '../toast/useToast'
import type { Scope } from './adapter'
import { getStarterQuestions, type StarterQuestion } from './starterQuestions'

const RETRY_MS = [10_000, 30_000, 60_000] // cumulative delays from the first empty response

/**
 * The starter questions for `scope`, while the chat is `empty`; `[]` otherwise. Fetches on mount and on
 * scope change. If the first response is empty and the chat has documents, refetches at RETRY_MS, until
 * questions arrive, the chat gets a message, the scope changes or the component unmounts.
 */
export function useStarterQuestions(scope: Scope, { empty, hasDocuments }: { empty: boolean; hasDocuments: boolean }) {
  const key = scope?.map((c) => c.id).join(',') ?? ''
  const [result, setResult] = useState<{ key: string; questions: StarterQuestion[] }>({ key, questions: [] })

  useEffect(() => {
    if (!empty) return
    let live = true
    const timers: ReturnType<typeof setTimeout>[] = []
    const load = async (first: boolean) => {
      const questions = await getStarterQuestions(scope)
      if (!live) return // the scope changed, the chat got a message, or it unmounted
      setResult({ key, questions })
      if (questions.length) {
        timers.forEach(clearTimeout)
        // Only when they arrive after a wait (an upload was still being indexed), not when a chat opens with them ready.
        if (!first) toasts.show({ variant: 'info', key: 'starter-questions-ready', title: 'Starter questions are ready', detail: 'They are shown on the empty chat.' })
      }      else if (first && hasDocuments) RETRY_MS.forEach((ms) => timers.push(setTimeout(() => load(false), ms)))
    }
    load(true)
    return () => {
      live = false
      timers.forEach(clearTimeout)
    }
  }, [scope, key, empty, hasDocuments])

  return empty && result.key === key ? result.questions : []
}
