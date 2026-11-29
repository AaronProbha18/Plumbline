import { useEffect, useState } from 'react'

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
