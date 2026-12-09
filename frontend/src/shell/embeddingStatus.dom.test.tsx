// @vitest-environment jsdom
import { cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { getEmbeddingStatus, useEmbeddingStatus } from './health'

const MISMATCH = { status: 'mismatch', configured: 'b', indexed: ['a'], unrecorded: 0 }

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(MISMATCH))))
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('reads GET /models/embeddings/status', async () => {
  expect(await getEmbeddingStatus()).toEqual(MISMATCH)
  expect((fetch as any).mock.calls[0][0]).toBe('/models/embeddings/status')
})

test('a failed request or a non-OK response is null, not an error', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))
  expect(await getEmbeddingStatus()).toBeNull()

  vi.stubGlobal('fetch', vi.fn(async () => new Response('{}', { status: 500 })))
  expect(await getEmbeddingStatus()).toBeNull()
})

test('the hook loads the status, and reads it again when the key changes', async () => {
  const { result, rerender } = renderHook(({ key }) => useEmbeddingStatus(key), { initialProps: { key: 1 } })
  expect(result.current).toBeNull()
  await waitFor(() => expect(result.current).toEqual(MISMATCH))

  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ ...MISMATCH, status: 'ok' }))))
  rerender({ key: 0 })

  await waitFor(() => expect(result.current?.status).toBe('ok'))
})
