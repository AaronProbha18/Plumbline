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
    })
  })

  it('names the file and the accepted types for an unsupported file, not the backend detail', async () => {
    respond(415, { detail: "unsupported file type '.png'; supported: .docx, .pdf" })
    const notes = new File(['x'], 'notes.txt')

    const outcome = await uploadDocument(notes, undefined, ['.pdf', '.docx']) // not sorted: the detail sorts them
    expect(outcome).toEqual({
      kind: 'unsupported',
      detail: 'Plumbline reads .docx and .pdf files.',
    })
  })

  it('falls back to PDF and Word (.docx) until the connector list has loaded', async () => {
    respond(415, { detail: "unsupported file type '.png'; supported: .docx, .pdf" })
    const notes = new File(['x'], 'notes.txt')

    expect((await uploadDocument(notes)).detail).toBe('Plumbline reads PDF and Word (.docx) files.')
  })

  it('reports an unreadable file', async () => {
    respond(422, { detail: 'unreadable PDF: Stream has ended unexpectedly' })

    const outcome = await uploadDocument(file)

    expect(outcome).toEqual({ kind: 'unreadable' }) // nothing of the server's text is kept
  })

  it('reports an embedding model mismatch, chosen by its code and not by its text', async () => {
    respond(409, { detail: 'Documents are indexed with a, but PLUMBLINE_EMBEDDINGS is b.', code: 'embedding_model_mismatch' })

    expect(await uploadDocument(file)).toEqual({ kind: 'embedding-mismatch' })
  })

  it('does not go by the message text: a 409 without the code is a plain failure', async () => {
    respond(409, { detail: 'Documents are indexed with a, but PLUMBLINE_EMBEDDINGS is b.' })
    expect(await uploadDocument(file)).toEqual({ kind: 'error' })

    respond(409, { detail: 'x', code: 'something_else' })
    expect((await uploadDocument(file)).kind).toBe('error')
  })

  it('hides internals on server errors', async () => {
    respond(500, { detail: 'psycopg OperationalError at db:5432' })

    expect(await uploadDocument(file)).toEqual({ kind: 'error' })
  })

  it('handles a network failure', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))

    expect((await uploadDocument(file)).kind).toBe('error')
  })
})
