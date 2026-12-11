/** The phrase the person types before anything is deleted; the API requires the same text. */
export const CONFIRM_PHRASE = 'delete everything'

/** POST /data/delete-everything. Throws on any non-2xx; the caller shows a generic message. */
export async function deleteEverything(includeDocuments: boolean): Promise<void> {
  const response = await fetch('/data/delete-everything', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirm: CONFIRM_PHRASE, include_documents: includeDocuments }),
  })
  if (!response.ok) throw new Error(`delete everything failed (${response.status})`)
}
