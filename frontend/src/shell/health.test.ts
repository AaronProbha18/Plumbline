import { afterEach, describe, expect, it, vi } from 'vitest'
import { getChatModel } from './health'

function respond(status: number, body?: object) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status })),
  )
}

afterEach(() => vi.unstubAllGlobals())

describe('getChatModel', () => {
  it('returns the model id', async () => {
    respond(200, { status: 'ok', chat_model: 'fake:chat' })

    expect(await getChatModel()).toBe('fake:chat')
    expect((fetch as any).mock.calls[0][0]).toBe('/health')
  })

  it('returns null when no model is configured', async () => {
    respond(200, { status: 'ok', chat_model: null })

    expect(await getChatModel()).toBeNull()
  })

  it('returns null on a server error', async () => {
    respond(500, { detail: 'boom' })

    expect(await getChatModel()).toBeNull()
  })

  it('returns null on a network failure', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))

    expect(await getChatModel()).toBeNull()
  })
})
