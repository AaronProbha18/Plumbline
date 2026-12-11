// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Job } from './api'
import { JOB_KEY, useRecheckAllJob } from './useRecheckAllJob'

const job = (over: Partial<Job> = {}): Job => ({ id: 'job_1', kind: 'recheck_all', state: 'running', done: 0, total: 3, result: null, error: null, ...over })
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

let current: Job
let fetchMock: ReturnType<typeof vi.fn>
const polls = () => fetchMock.mock.calls.filter(([url]) => String(url).startsWith('/jobs/')).length

beforeEach(() => {
  vi.useFakeTimers()
  sessionStorage.clear()
  current = job()
  fetchMock = vi.fn(async (_url: string, init?: RequestInit) => (init?.method === 'POST' ? json({ job_id: 'job_1' }, 202) : json(current)))
  vi.stubGlobal('fetch', fetchMock)
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

test('start posts the range, stores the id and polls every second until the job succeeds', async () => {
  const onFinish = vi.fn()
  const { result } = renderHook(() => useRecheckAllJob(onFinish))

  await act(() => result.current.start(30))

  expect(fetchMock).toHaveBeenCalledWith('/unanswered/recheck-all', expect.objectContaining({ method: 'POST', body: JSON.stringify({ days: 30 }) }))
  expect(sessionStorage.getItem(JOB_KEY)).toBe('job_1')
  expect(result.current.running).toBe(true)
  expect(result.current.job).toMatchObject({ state: 'running', done: 0 })

  current = job({ done: 2 })
  await act(() => vi.advanceTimersByTimeAsync(1000))
  expect(result.current.job?.done).toBe(2)
  expect(polls()).toBe(2)

  current = job({ state: 'succeeded', done: 3, result: { resolved: 2, still: 1, failed: [] } })
  await act(() => vi.advanceTimersByTimeAsync(1000))
  expect(result.current.job?.state).toBe('succeeded')
  expect(result.current.running).toBe(false)
  expect(sessionStorage.getItem(JOB_KEY)).toBeNull()
  expect(onFinish).toHaveBeenCalledTimes(1)
  expect(onFinish).toHaveBeenCalledWith(expect.objectContaining({ state: 'succeeded' }))

  await act(() => vi.advanceTimersByTimeAsync(5000))
  expect(polls()).toBe(3) // polling stopped at the end
})

test('a failed job finishes the run with the failed job', async () => {
  const onFinish = vi.fn()
  const { result } = renderHook(() => useRecheckAllJob(onFinish))
  await act(() => result.current.start(null))

  current = job({ state: 'failed', error: 'job failed' })
  await act(() => vi.advanceTimersByTimeAsync(1000))

  expect(result.current.running).toBe(false)
  expect(result.current.lost).toBe(false) // the page shows the stopped text from the failed job itself
  expect(onFinish).toHaveBeenCalledWith(expect.objectContaining({ state: 'failed' }))
})

test('on mount it resumes the id stored for this tab', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_1')
  current = job({ done: 1 })

  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))
  expect(result.current.running).toBe(true)
  await act(() => vi.advanceTimersByTimeAsync(0))

  expect(fetchMock).toHaveBeenCalledWith('/jobs/job_1')
  expect(result.current.job?.done).toBe(1)
})

test('unmounting stops polling and keeps the stored id', async () => {
  const { result, unmount } = renderHook(() => useRecheckAllJob(vi.fn()))
  await act(() => result.current.start(7))
  const before = polls()

  unmount()
  await act(() => vi.advanceTimersByTimeAsync(5000))

  expect(polls()).toBe(before)
  expect(sessionStorage.getItem(JOB_KEY)).toBe('job_1')
})

test('starting while one runs joins the same job (200 with its id)', async () => {
  fetchMock.mockImplementation(async (_url: string, init?: RequestInit) => (init?.method === 'POST' ? json({ job_id: 'job_1' }, 200) : json(current)))
  sessionStorage.setItem(JOB_KEY, 'job_1')
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))
  await act(() => vi.advanceTimersByTimeAsync(0))

  await act(() => result.current.start(30))

  expect(sessionStorage.getItem(JOB_KEY)).toBe('job_1')
  expect(result.current.running).toBe(true)
})

test('a failed start is lost and does not run', async () => {
  fetchMock.mockImplementation(async () => new Response(null, { status: 500 }))
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))

  await act(() => result.current.start(30))

  expect(result.current.lost).toBe(true)
  expect(result.current.running).toBe(false)
})

const failPolls = (status: number) =>
  fetchMock.mockImplementation(async (_url: string, init?: RequestInit) => (init?.method === 'POST' ? json({ job_id: 'job_1' }, 202) : new Response(null, { status })))

test('a 404 for the stored id means the row is gone: stops at once, clears the id and shows no error', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_gone')
  failPolls(404)
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))

  await act(() => vi.advanceTimersByTimeAsync(0))

  expect(polls()).toBe(1)
  expect(result.current.lost).toBe(false)
  expect(result.current.running).toBe(false)
  expect(sessionStorage.getItem(JOB_KEY)).toBeNull()
})

test('one failed poll is retried after 1 s and a success carries on', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_1')
  failPolls(500)
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))
  await act(() => vi.advanceTimersByTimeAsync(0))
  expect(polls()).toBe(1)
  expect(result.current.lost).toBe(false)
  expect(result.current.running).toBe(true)

  current = job({ done: 2 })
  fetchMock.mockImplementation(async () => json(current))
  await act(() => vi.advanceTimersByTimeAsync(999))
  expect(polls()).toBe(1)
  await act(() => vi.advanceTimersByTimeAsync(1))
  expect(polls()).toBe(2)
  expect(result.current.job?.done).toBe(2)
  expect(result.current.lost).toBe(false)
})

test('four failures in a row stop, retrying after 1 s, 2 s then 4 s', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_1')
  failPolls(500)
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))
  await act(() => vi.advanceTimersByTimeAsync(0))
  expect(polls()).toBe(1)

  await act(() => vi.advanceTimersByTimeAsync(999))
  expect(polls()).toBe(1)
  await act(() => vi.advanceTimersByTimeAsync(1))
  expect(polls()).toBe(2)

  await act(() => vi.advanceTimersByTimeAsync(1999))
  expect(polls()).toBe(2)
  await act(() => vi.advanceTimersByTimeAsync(1))
  expect(polls()).toBe(3)

  await act(() => vi.advanceTimersByTimeAsync(3999))
  expect(polls()).toBe(3)
  await act(() => vi.advanceTimersByTimeAsync(1))
  expect(polls()).toBe(4)

  expect(result.current.lost).toBe(true)
  expect(result.current.running).toBe(false)
  expect(sessionStorage.getItem(JOB_KEY)).toBeNull()
  await act(() => vi.advanceTimersByTimeAsync(10000))
  expect(polls()).toBe(4)
})

test('a success resets the failure count', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_1')
  let n = 0
  fetchMock.mockImplementation(async () => (++n % 2 === 1 ? new Response(null, { status: 500 }) : json(current)))
  const { result } = renderHook(() => useRecheckAllJob(vi.fn()))

  await act(() => vi.advanceTimersByTimeAsync(10000)) // fail, ok, fail, ok ...

  expect(polls()).toBeGreaterThan(4)
  expect(result.current.lost).toBe(false)
  expect(result.current.running).toBe(true)
})

test('unmounting while a retry is waiting stops polling', async () => {
  sessionStorage.setItem(JOB_KEY, 'job_1')
  failPolls(500)
  const { unmount } = renderHook(() => useRecheckAllJob(vi.fn()))
  await act(() => vi.advanceTimersByTimeAsync(0))

  unmount()
  await act(() => vi.advanceTimersByTimeAsync(10000))

  expect(polls()).toBe(1)
})
