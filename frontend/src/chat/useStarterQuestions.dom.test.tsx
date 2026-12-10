// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Scope } from './adapter'
import { toasts } from '../toast/useToast'
import { getStarterQuestions, type StarterQuestion } from './starterQuestions'
import { useStarterQuestions } from './useStarterQuestions'

vi.mock('./starterQuestions')
const get = vi.mocked(getStarterQuestions)

const q = (question: string): StarterQuestion => ({ question, document_id: 'doc_A', document_title: 'Returns' })
const A: Scope = [{ id: 'col_A', name: 'A' }]
const B: Scope = [{ id: 'col_B', name: 'B' }]
const open = { empty: true, hasDocuments: true }

const settle = () => act(() => vi.advanceTimersByTimeAsync(0))
const advance = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

beforeEach(() => {
  vi.useFakeTimers()
  get.mockReset()
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('starter questions ready toast', () => {
  it('shows an info toast when questions arrive after a wait, not when they are ready on open', async () => {
    const show = vi.spyOn(toasts, 'show')
    get.mockResolvedValue([q('One?')])
    renderHook(() => useStarterQuestions(null, open))
    await settle()
    expect(show).not.toHaveBeenCalled()

    cleanup()
    get.mockReset().mockResolvedValueOnce([]).mockResolvedValue([q('Late?')])
    renderHook(() => useStarterQuestions(null, open))
    await settle()
    expect(show).not.toHaveBeenCalled()
    await advance(10_000)

    expect(show).toHaveBeenCalledOnce()
    expect(show.mock.calls[0][0]).toMatchObject({ variant: 'info', title: 'Starter questions are ready' })
    show.mockRestore()
  })
})

describe('useStarterQuestions', () => {
  it('fetches on mount and returns the questions', async () => {
    get.mockResolvedValue([q('One?')])
    const { result } = renderHook(() => useStarterQuestions(null, open))
    await settle()

    expect(get).toHaveBeenCalledWith(null)
    expect(result.current).toEqual([q('One?')])
  })

  it('refetches at 10 s, 30 s and 60 s after an empty response, then stops', async () => {
    get.mockResolvedValue([])
    renderHook(() => useStarterQuestions(null, open))
    await settle()
    expect(get).toHaveBeenCalledTimes(1)

    await advance(9_999)
    expect(get).toHaveBeenCalledTimes(1)
    await advance(1)
    expect(get).toHaveBeenCalledTimes(2)
    await advance(20_000)
    expect(get).toHaveBeenCalledTimes(3)
    await advance(30_000)
    expect(get).toHaveBeenCalledTimes(4)
    await advance(600_000)
    expect(get).toHaveBeenCalledTimes(4)
  })

  it('stops retrying when questions arrive', async () => {
    get.mockResolvedValueOnce([]).mockResolvedValue([q('Late?')])
    const { result } = renderHook(() => useStarterQuestions(null, open))
    await settle()
    await advance(10_000)

    expect(result.current).toEqual([q('Late?')])
    await advance(600_000)
    expect(get).toHaveBeenCalledTimes(2)
  })

  it('stops when the chat gets its first message, and shows nothing', async () => {
    get.mockResolvedValue([])
    const { result, rerender } = renderHook((p) => useStarterQuestions(null, p), { initialProps: open })
    await settle()
    rerender({ empty: false, hasDocuments: true })
    await advance(600_000)

    expect(get).toHaveBeenCalledTimes(1)
    expect(result.current).toEqual([])
  })

  it('a scope change restarts the schedule for the new scope', async () => {
    get.mockResolvedValue([])
    const { rerender } = renderHook((s) => useStarterQuestions(s, open), { initialProps: A })
    await settle()
    await advance(10_000)
    expect(get).toHaveBeenCalledTimes(2)

    rerender(B)
    await settle()
    expect(get).toHaveBeenLastCalledWith(B)
    expect(get).toHaveBeenCalledTimes(3)
    await advance(10_000)
    expect(get).toHaveBeenCalledTimes(4)
    expect(get).toHaveBeenLastCalledWith(B)
    await advance(20_000)
    await advance(30_000)
    await advance(600_000)
    expect(get).toHaveBeenCalledTimes(6) // B's 10 s, 30 s and 60 s; A's schedule is gone
  })

  it('leaves no timer behind on unmount', async () => {
    get.mockResolvedValue([])
    const { unmount } = renderHook(() => useStarterQuestions(null, open))
    await settle()
    await advance(10_000)
    unmount()
    await advance(600_000)

    expect(get).toHaveBeenCalledTimes(2)
    expect(vi.getTimerCount()).toBe(0)
  })

  it('does not retry when there are no documents', async () => {
    get.mockResolvedValue([])
    renderHook(() => useStarterQuestions(null, { empty: true, hasDocuments: false }))
    await settle()
    await advance(600_000)

    expect(get).toHaveBeenCalledTimes(1)
  })

  it('starts the retry schedule when documents appear after an initial fetch without any', async () => {
    get.mockResolvedValue([])
    const { rerender } = renderHook((p) => useStarterQuestions(null, p), { initialProps: { empty: true, hasDocuments: false } })
    await settle()
    await advance(600_000)
    expect(get).toHaveBeenCalledTimes(1)

    rerender(open)
    await settle()
    expect(get).toHaveBeenCalledTimes(2)
    await advance(10_000)
    await advance(20_000)
    await advance(30_000)
    expect(get).toHaveBeenCalledTimes(5)
    await advance(600_000)
    expect(get).toHaveBeenCalledTimes(5)
  })

  it('ignores a response for a scope that is no longer current', async () => {
    let resolveA!: (v: StarterQuestion[]) => void
    get.mockImplementation((s) => (s === A ? new Promise((r) => (resolveA = r)) : Promise.resolve([q('For B?')])))
    const { result, rerender } = renderHook((s) => useStarterQuestions(s, open), { initialProps: A })
    rerender(B)
    await settle()
    await act(async () => resolveA([q('For A?')]))

    expect(result.current).toEqual([q('For B?')])
  })
})
