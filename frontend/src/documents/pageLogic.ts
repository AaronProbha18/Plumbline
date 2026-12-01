import { type UploadOutcome, uploadDocument } from '../upload/api'
import type { Selection } from '../collections/CollectionsPanel'
import type { DocumentSummary } from './api'

export type TypeFilter = 'all' | 'pdf' | 'docx'

export function description(documents: number, collections: number): string {
  const n = `${documents} ${documents === 1 ? 'document' : 'documents'}`
  if (collections === 0) return `${n}. Plumbline answers only from these.`
  return `${n} in ${collections} ${collections === 1 ? 'collection' : 'collections'}. A document can be in several collections.`
}

/** Title contains the query (any case), and the connector matches the type unless it is "all". */
export function filterDocuments(documents: DocumentSummary[], query: string, type: TypeFilter): DocumentSummary[] {
  const q = query.trim().toLowerCase()
  return documents.filter(
    (d) => d.title.toLowerCase().includes(q) && (type === 'all' || d.connector === type),
  )
}

/** The documents in the selected collection, those in none for "unsorted", or all of them. */
export function filterBySelection(documents: DocumentSummary[], selected: Selection): DocumentSummary[] {
  if (selected === 'all') return documents
  if (selected === 'unsorted') return documents.filter((d) => d.collections.length === 0)
  return documents.filter((d) => d.collections.some((c) => c.id === selected))
}

/** Documents per connector name. */
export function countByConnector(documents: DocumentSummary[]): Record<string, number> {
  const counts: Record<string, number> = {}
  for (const d of documents) counts[d.connector] = (counts[d.connector] ?? 0) + 1
  return counts
}

/** Uploads one file (into `collectionId` when given) and asks for a refresh when the list or a count changed. */
export async function uploadAndRefresh(
  file: File,
  refresh: () => void,
  upload: typeof uploadDocument = uploadDocument,
  collectionId?: string,
): Promise<UploadOutcome> {
  const outcome = await upload(file, collectionId)
  // An already-indexed file is only news when it just joined the collection.
  if (outcome.kind === 'indexed' || (collectionId && outcome.kind === 'already-indexed')) refresh()
  return outcome
}
