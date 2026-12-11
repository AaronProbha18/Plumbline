import { afterEach, describe, expect, it, vi } from 'vitest'
import { CONFIRM_PHRASE, deleteEverything } from './api'

afterEach(() => vi.unstubAllGlobals())

function stubFetch(status: number) {
  const fetchMock = vi.fn(async () => new Response(status === 200 ? '{}' : null, { status }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('deleteEverything', () => {
  it.each([false, true])('posts the phrase and include_documents=%s as JSON', async (include) => {
    const fetchMock = stubFetch(200)

    await deleteEverything(include)

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/data/delete-everything')
    expect(init.method).toBe('POST')
    expect(init.headers).toEqual({ 'Content-Type': 'application/json' }) // the API refuses any other type
    expect(JSON.parse(init.body as string)).toEqual({ confirm: 'delete everything', include_documents: include })
  })

  it('sends the phrase the dialog asks for', () => {
    expect(CONFIRM_PHRASE).toBe('delete everything')
  })

  it.each([422, 500, 503])('throws on %i', async (status) => {
    stubFetch(status)
    await expect(deleteEverything(false)).rejects.toThrow(String(status))
  })

  it('throws when the network fails', async () => {
    vi.stubGlobal('fetch', async () => {
      throw new TypeError('network down')
    })
    await expect(deleteEverything(false)).rejects.toThrow('network down')
  })
})
