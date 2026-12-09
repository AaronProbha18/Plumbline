import { useCallback, useEffect, useRef, useState } from 'react'

/** The chat model id from GET /health, or null when none is configured or the request fails. Never throws. */
export async function getChatModel(): Promise<string | null> {
  try {
    const response = await fetch('/health')
    if (!response.ok) return null
    return (await response.json()).chat_model ?? null
  } catch {
    return null
  }
}

/** The chat model id, fetched once on mount; null until loaded and whenever none is available. */
export function useChatModel() {
  const [model, setModel] = useState<string | null>(null)
  useEffect(() => {
    let stale = false
    getChatModel().then((m) => !stale && setModel(m))
    return () => {
      stale = true
    }
  }, [])
  return model
}

export type ModelStatus = { status: 'checking' | 'active' | 'unavailable'; reason: string | null }

const CHECKING: ModelStatus = { status: 'checking', reason: null }
const RECHECK_MS = 60_000

/** GET /models/chat/status; a failed request counts as unavailable. Never throws. */
async function getModelStatus(refresh: boolean): Promise<ModelStatus> {
  try {
    const response = await fetch(`/models/chat/status${refresh ? '?refresh=true' : ''}`)
    if (!response.ok) throw new Error(String(response.status))
    return await response.json()
  } catch {
    return { status: 'unavailable', reason: 'Model check failed' }
  }
}

/** The chat model's checked status: Checking until the first result, then re-checked every 60 s.
 *  `recheck` asks the server to skip its cache (after a failed answer). */
export function useModelStatus() {
  const [status, setStatus] = useState<ModelStatus>(CHECKING)
  const alive = useRef(true)
  const check = useCallback(async (refresh: boolean) => {
    const result = await getModelStatus(refresh)
    if (alive.current) setStatus(result)
  }, [])
  useEffect(() => {
    alive.current = true
    void check(false)
    const timer = setInterval(() => void check(false), RECHECK_MS)
    return () => {
      alive.current = false
      clearInterval(timer)
    }
  }, [check])
  const recheck = useCallback(() => check(true), [check])
  return { status, recheck }
}

export type EmbeddingStatus = {
  status: 'ok' | 'mismatch'
  configured: string | null
  indexed: string[]
  unrecorded: number
}

/** GET /models/embeddings/status, or null when the request fails (no banner then). Never throws. */
export async function getEmbeddingStatus(): Promise<EmbeddingStatus | null> {
  try {
    const response = await fetch('/models/embeddings/status')
    return response.ok ? await response.json() : null
  } catch {
    return null
  }
}

/** The embedding model check: fetched on mount and again whenever `refreshKey` changes. */
export function useEmbeddingStatus(refreshKey: number): EmbeddingStatus | null {
  const [status, setStatus] = useState<EmbeddingStatus | null>(null)
  useEffect(() => {
    let stale = false
    getEmbeddingStatus().then((s) => !stale && setStatus(s))
    return () => {
      stale = true
    }
  }, [refreshKey])
  return status
}
