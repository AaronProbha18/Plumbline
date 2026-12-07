import type { Scope } from './adapter'

export type StarterQuestion = { question: string; document_id: string; document_title: string }

/** GET /starter-questions, one `scope` param per collection (none for All documents). Resolves to `[]` on any failure. */
export async function getStarterQuestions(scope: Scope): Promise<StarterQuestion[]> {
  const params = new URLSearchParams()
  scope?.forEach((c) => params.append('scope', c.id))
  const query = params.size ? `?${params}` : ''
  try {
    const response = await fetch(`/starter-questions${query}`)
    if (!response.ok) return []
    return (await response.json()).questions ?? []
  } catch {
    return []
  }
}
