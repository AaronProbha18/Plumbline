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
