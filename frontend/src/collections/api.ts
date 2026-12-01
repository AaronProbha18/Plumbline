export type Collection = { id: string; name: string; document_count: number }

const path = (id: string) => `/collections/${encodeURIComponent(id)}`
const memberPath = (id: string, documentId: string) => `${path(id)}/documents/${encodeURIComponent(documentId)}`
const JSON_HEADERS = { 'Content-Type': 'application/json' }

/** GET /collections, ordered by name. Throws on any failure; the caller shows a generic message. */
export async function listCollections(): Promise<Collection[]> {
  const response = await fetch('/collections')
  if (!response.ok) throw new Error(`list collections failed (${response.status})`)
  return response.json()
}

export type SaveResult =
  | { kind: 'saved'; collection: Collection }
  | { kind: 'duplicate' }
  | { kind: 'invalid' }
  | { kind: 'not-found' }

async function saved(response: Response, ok: number, what: string): Promise<SaveResult> {
  if (response.status === ok) return { kind: 'saved', collection: await response.json() }
  if (response.status === 409) return { kind: 'duplicate' }
  if (response.status === 422) return { kind: 'invalid' }
  if (response.status === 404) return { kind: 'not-found' }
  throw new Error(`${what} failed (${response.status})`)
}

/** POST /collections. 409 is `duplicate`, 422 `invalid`; throws on anything else. */
export async function createCollection(name: string): Promise<SaveResult> {
  const response = await fetch('/collections', { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify({ name }) })
  return saved(response, 201, 'create collection')
}

/** PATCH /collections/{id}. 409 is `duplicate`, 422 `invalid`, 404 `not-found`; throws on anything else. */
export async function renameCollection(id: string, name: string): Promise<SaveResult> {
  const response = await fetch(path(id), { method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ name }) })
  return saved(response, 200, 'rename collection')
}

/** DELETE /collections/{id}. Throws on anything but 204 and 404 (already gone). */
export async function deleteCollection(id: string): Promise<'deleted' | 'not-found'> {
  const response = await fetch(path(id), { method: 'DELETE' })
  if (response.status === 204) return 'deleted'
  if (response.status === 404) return 'not-found'
  throw new Error(`delete collection failed (${response.status})`)
}

/** PUT (add) or DELETE (remove) /collections/{id}/documents/{documentId}. Throws on anything but 204. */
export async function setMembership(id: string, documentId: string, member: boolean): Promise<void> {
  const response = await fetch(memberPath(id, documentId), { method: member ? 'PUT' : 'DELETE' })
  if (response.status !== 204) throw new Error(`set membership failed (${response.status})`)
}
