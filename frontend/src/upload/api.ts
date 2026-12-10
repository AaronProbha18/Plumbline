export type UploadOutcome = {
  kind: 'indexed' | 'already-indexed' | 'unsupported' | 'unreadable' | 'embedding-mismatch' | 'error'
  message: string
  /** The accepted types, for the toast's detail line. Only for an unsupported file. */
  detail?: string
}

const types = (extensions?: string[]) =>
  extensions?.length ? new Intl.ListFormat('en', { type: 'conjunction' }).format([...extensions].sort()) : 'PDF and Word (.docx)'

/** POST /documents, optionally into a collection, and turn the response into user-facing feedback (contract: task 5.4).
 * `extensions` are the accepted types from GET /connectors, named in the unsupported-file message; omit until loaded. */
export async function uploadDocument(file: File, collectionId?: string, extensions?: string[]): Promise<UploadOutcome> {
  const form = new FormData()
  form.append('file', file)
  if (collectionId) form.append('collection_id', collectionId)
  let response: Response
  try {
    response = await fetch('/documents', { method: 'POST', body: form })
  } catch {
    return { kind: 'error', message: 'Upload failed. Try again.' }
  }
  const body = await response.json().catch(() => ({}))
  switch (response.status) {
    case 201:
      return { kind: 'indexed', message: `Indexed "${body.title}" (${body.chunks} sections).` }
    case 200:
      return { kind: 'already-indexed', message: `"${body.title}" is already indexed.` }
    case 415: {
      const detail = `Plumbline reads ${types(extensions)} files.`
      return { kind: 'unsupported', message: `${file.name} wasn't added. ${detail}`, detail }
    }
    case 422:
      return { kind: 'unreadable', message: `Couldn't read this file: ${body.detail}` }
    case 409:
      // Keyed on the error's code, never its text. The detail names both models and the two fixes.
      if (body.code === 'embedding_model_mismatch') return { kind: 'embedding-mismatch', message: body.detail }
      return { kind: 'error', message: 'Upload failed. Try again.' }
    default:
      return { kind: 'error', message: 'Upload failed. Try again.' }
  }
}
