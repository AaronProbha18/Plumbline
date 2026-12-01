import { afterEach, describe, expect, it, vi } from 'vitest'
import { createCollection, deleteCollection, listCollections, renameCollection, setMembership } from './api'

function respond(status: number, body?: object) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status })),
  )
}

afterEach(() => vi.unstubAllGlobals())

const hr = { id: 'col_A', name: 'HR Policies', document_count: 3 }

describe('listCollections', () => {
  it('returns the collections in the order given', async () => {
    respond(200, [hr])

    expect(await listCollections()).toEqual([hr])
    expect((fetch as any).mock.calls[0][0]).toBe('/collections')
  })

  it('throws on a server error and when offline', async () => {
    respond(500, { detail: 'psycopg OperationalError' })
    await expect(listCollections()).rejects.toThrow()
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')))
    await expect(listCollections()).rejects.toThrow()
  })
})

describe.each([
  ['createCollection', (name: string) => createCollection(name), 201],
  ['renameCollection', (name: string) => renameCollection('col_A', name), 200],
] as const)('%s', (_, call, ok) => {
  it('returns the saved collection', async () => {
    respond(ok, hr)
    expect(await call('HR Policies')).toEqual({ kind: 'saved', collection: hr })
  })

  it('maps 409, 422 and 404', async () => {
    respond(409, { detail: 'x' })
    expect(await call('x')).toEqual({ kind: 'duplicate' })
    respond(422, { detail: 'x' })
    expect(await call('x')).toEqual({ kind: 'invalid' })
    respond(404, { detail: 'x' })
    expect(await call('x')).toEqual({ kind: 'not-found' })
  })

  it('throws on a server error', async () => {
    respond(500)
    await expect(call('x')).rejects.toThrow()
  })
})

describe('requests', () => {
  it('create POSTs the name as JSON', async () => {
    respond(201, hr)
    await createCollection('HR Policies')
    const [url, init] = (fetch as any).mock.calls[0]
    expect(url).toBe('/collections')
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({ name: 'HR Policies' })
  })

  it('rename PATCHes the encoded id', async () => {
    respond(200, hr)
    await renameCollection('col_a/b', 'New')
    const [url, init] = (fetch as any).mock.calls[0]
    expect(url).toBe('/collections/col_a%2Fb')
    expect(init.method).toBe('PATCH')
  })
})

describe('deleteCollection', () => {
  it('reports deleted on 204 and not-found on 404', async () => {
    respond(204)
    expect(await deleteCollection('col_A')).toBe('deleted')
    expect((fetch as any).mock.calls[0][1].method).toBe('DELETE')
    respond(404)
    expect(await deleteCollection('col_A')).toBe('not-found')
  })

  it('throws on a server error', async () => {
    respond(500)
    await expect(deleteCollection('col_A')).rejects.toThrow()
  })
})

describe('setMembership', () => {
  it('sends PUT to add and DELETE to remove, with encoded ids', async () => {
    respond(204)
    await setMembership('col_A', 'doc/1', true)
    expect((fetch as any).mock.calls[0][0]).toBe('/collections/col_A/documents/doc%2F1')
    expect((fetch as any).mock.calls[0][1].method).toBe('PUT')
    await setMembership('col_A', 'doc_1', false)
    expect((fetch as any).mock.calls[1][1].method).toBe('DELETE')
  })

  it('throws on 404 and 500', async () => {
    respond(404)
    await expect(setMembership('col_A', 'doc_1', true)).rejects.toThrow()
    respond(500)
    await expect(setMembership('col_A', 'doc_1', false)).rejects.toThrow()
  })
})
