// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { useModelStatus } from './health'

let body: object
const json = () => new Response(JSON.stringify(body))

beforeEach(() => {
  vi.useFakeTimers()
  body = { status: 'unavailable', reason: 'Model server not reachable' }
  vi.stubGlobal('fetch', vi.fn(async () => json()))
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

test('starts as Checking, then shows the first result', async () => {
  const { result } = renderHook(() => useModelStatus())
  expect(result.current.status).toEqual({ status: 'checking', reason: null })

  await act(() => vi.advanceTimersByTimeAsync(0))

  expect(result.current.status).toEqual({ status: 'unavailable', reason: 'Model server not reachable' })
  expect((fetch as any).mock.calls[0][0]).toBe('/models/chat/status')
})

test('recovers from unavailable to active on the 60 s re-check, without a reload', async () => {
  const { result } = renderHook(() => useModelStatus())
  await act(() => vi.advanceTimersByTimeAsync(0))
  body = { status: 'active', reason: null }

  await act(() => vi.advanceTimersByTimeAsync(60_000))

  expect(result.current.status).toEqual({ status: 'active', reason: null })
})

test('recheck asks the server to skip its cache', async () => {
  const { result } = renderHook(() => useModelStatus())
  await act(() => vi.advanceTimersByTimeAsync(0))

  await act(() => result.current.recheck())

  expect((fetch as any).mock.calls.at(-1)[0]).toBe('/models/chat/status?refresh=true')
})

test('a failed request is unavailable, not an error', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))
  const { result } = renderHook(() => useModelStatus())

  await act(() => vi.advanceTimersByTimeAsync(0))

  expect(result.current.status.status).toBe('unavailable')
})

test('stops re-checking on unmount', async () => {
  const { unmount } = renderHook(() => useModelStatus())
  await act(() => vi.advanceTimersByTimeAsync(0))
  unmount()
  const calls = (fetch as any).mock.calls.length

  await vi.advanceTimersByTimeAsync(120_000)

  expect((fetch as any).mock.calls.length).toBe(calls)
})
