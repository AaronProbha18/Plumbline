import { afterEach, describe, expect, it, vi } from 'vitest'
import { dismissUnanswered, listUnanswered, recheckUnanswered, restoreUnanswered } from './api'

afterEach(() => vi.unstubAllGlobals())

function stubFetch(status: number, body?: object) {
  const fetchMock = vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('listUnanswered', () => {
  it('asks for all time without a days parameter', async () => {
    const fetchMock = stubFetch(200, { items: [], counts: { open: 0, dismissed: 0 } })
    expect(await listUnanswered(null)).toEqual({ items: [], counts: { open: 0, dismissed: 0 } })
    expect(fetchMock).toHaveBeenCalledWith('/unanswered')
  })

  it.each([7, 30, 90] as const)('asks for the last %i days', async (days) => {
    const fetchMock = stubFetch(200, { items: [], counts: { open: 0, dismissed: 0 } })
    await listUnanswered(days)
    expect(fetchMock).toHaveBeenCalledWith(`/unanswered?days=${days}`)
  })

  it('asks for dismissed groups, with or without a range', async () => {
    const fetchMock = stubFetch(200, { items: [], counts: { open: 0, dismissed: 0 } })
    await listUnanswered(null, true)
    await listUnanswered(30, true)
    expect(fetchMock).toHaveBeenNthCalledWith(1, '/unanswered?dismissed=true')
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/unanswered?days=30&dismissed=true')
  })

  it('returns the items with the dismissal detail and the tab counts', async () => {
    const item = {
      id: 'uq_1',
      dismissal_reason: 'fixed',
      dismissed_at: '2026-01-02T00:00:00Z',
      count_since_dismissed: 1,
      may_be_answered: false,
      question: 'Q?',
      count: 2,
      last_asked_at: '2026-01-03',
      reason: 'marked_wrong',
      feedback_reason: 'wrong',
    }
    const body = { items: [item], counts: { open: 3, dismissed: 1 } }
    stubFetch(200, body)
    expect(await listUnanswered(30, true)).toEqual(body)
  })

  it('throws on a 500', async () => {
    stubFetch(500)
    await expect(listUnanswered(30)).rejects.toThrow()
  })
})

describe('dismissUnanswered', () => {
  it('posts the reason and note as JSON', async () => {
    const fetchMock = stubFetch(204)
    await dismissUnanswered('uq_1', { reason: 'fixed', note: 'docs updated' })
    expect(fetchMock).toHaveBeenCalledWith('/unanswered/uq_1/dismiss', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason: 'fixed', note: 'docs updated' }),
    })
  })

  it.each([404, 422, 500])('throws on %i', async (status) => {
    stubFetch(status)
    await expect(dismissUnanswered('uq_1')).rejects.toThrow()
  })
})

describe('restoreUnanswered', () => {
  it('posts to the restore path', async () => {
    const fetchMock = stubFetch(204)
    await restoreUnanswered('uq_1')
    expect(fetchMock).toHaveBeenCalledWith('/unanswered/uq_1/restore', { method: 'POST' })
  })

  it('throws on 404', async () => {
    stubFetch(404)
    await expect(restoreUnanswered('uq_1')).rejects.toThrow()
  })
})

describe('recheckUnanswered', () => {
  it('posts to the recheck path and returns the result', async () => {
    const fetchMock = stubFetch(200, { resolved: true, document_title: 'Leave policy' })
    expect(await recheckUnanswered('uq_1')).toEqual({ resolved: true, document_title: 'Leave policy' })
    expect(fetchMock).toHaveBeenCalledWith('/unanswered/uq_1/recheck', { method: 'POST' })
  })

  it.each([404, 503])('throws on %i', async (status) => {
    stubFetch(status)
    await expect(recheckUnanswered('uq_1')).rejects.toThrow()
  })
})
