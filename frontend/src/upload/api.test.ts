import { afterEach, describe, expect, it, vi } from 'vitest'
import { uploadDocument } from './api'

const file = new File(['%PDF'], 'returns.pdf', { type: 'application/pdf' })

function respond(status: number, body: object) {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(body), { status })))
}

afterEach(() => vi.unstubAllGlobals())

describe('uploadDocument', () => {
  it('reports a newly indexed document', async () => {
    respond(201, { title: 'Returns Policy', chunks: 3, created: true })

    expect(await uploadDocument(file)).toEqual({
      kind: 'indexed',
      message: 'Indexed "Returns Policy" (3 sections).',
    })
    const [url, init] = (fetch as any).mock.calls[0]
    expect(url).toBe('/documents')
    expect(init.method).toBe('POST')
    expect((init.body as FormData).get('file')).toBeInstanceOf(File)
  })

  it('sends collection_id only when a collection is given', async () => {
    respond(201, { title: 'Returns Policy', chunks: 3, created: true })

    await uploadDocument(file, 'col_A')
    await uploadDocument(file)

    const [first, second] = (fetch as any).mock.calls.map(([, init]: [string, RequestInit]) => init.body as FormData)
    expect(first.get('collection_id')).toBe('col_A')
    expect(second.has('collection_id')).toBe(false)
  })

  it('reports an already indexed document', async () => {
    respond(200, { title: 'Returns Policy', chunks: 3, created: false })

    expect(await uploadDocument(file)).toEqual({
      kind: 'already-indexed',
      message: '"Returns Policy" is already indexed.',
    })
  })

  it('names the file and the accepted types for an unsupported file, not the backend detail', async () => {
    respond(415, { detail: "unsupported file type '.png'; supported: .docx, .pdf" })
    const notes = new File(['x'], 'notes.txt')

    const outcome = await uploadDocument(notes, undefined, ['.pdf', '.docx']) // not sorted: the message sorts them
    expect(outcome).toEqual({
      kind: 'unsupported',
      message: "notes.txt wasn't added. Plumbline reads .docx and .pdf files.",
      detail: 'Plumbline reads .docx and .pdf files.',
    })
  })

  it('falls back to PDF and Word (.docx) until the connector list has loaded', async () => {
    respond(415, { detail: "unsupported file type '.png'; supported: .docx, .pdf" })
    const notes = new File(['x'], 'notes.txt')

    expect((await uploadDocument(notes)).message).toBe("notes.txt wasn't added. Plumbline reads PDF and Word (.docx) files.")
  })

  it('reports an unreadable file', async () => {
    respond(422, { detail: 'unreadable PDF: Stream has ended unexpectedly' })

    const outcome = await uploadDocument(file)

    expect(outcome.kind).toBe('unreadable')
    expect(outcome.message).not.toContain('Stream has ended') // never the server's text
  })

  it('shows both models and the fix for an embedding model mismatch, chosen by its code', async () => {
    const detail = 'Documents are indexed with a, but PLUMBLINE_EMBEDDINGS is b. Switch it back, or delete the documents.'
    respond(409, { detail, code: 'embedding_model_mismatch' })

    expect(await uploadDocument(file)).toEqual({ kind: 'embedding-mismatch', message: detail })
  })

  it('does not go by the message text: a 409 without the code is a plain failure', async () => {
    respond(409, { detail: 'Documents are indexed with a, but PLUMBLINE_EMBEDDINGS is b.' })
    expect(await uploadDocument(file)).toEqual({ kind: 'error', message: 'Upload failed. Try again.' })

    respond(409, { detail: 'x', code: 'something_else' })
    expect((await uploadDocument(file)).kind).toBe('error')
  })

  it('hides internals on server errors', async () => {
    respond(500, { detail: 'psycopg OperationalError at db:5432' })

    expect(await uploadDocument(file)).toEqual({ kind: 'error', message: 'Upload failed. Try again.' })
  })

  it('handles a network failure', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))

    expect((await uploadDocument(file)).kind).toBe('error')
  })
})
