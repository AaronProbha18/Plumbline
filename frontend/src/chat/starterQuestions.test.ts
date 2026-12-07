import { afterEach, describe, expect, it, vi } from 'vitest'
import { getStarterQuestions } from './starterQuestions'

const q = { question: 'What is the returns window?', document_id: 'doc_A', document_title: 'Returns' }

function respond(status: number, body?: object) {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status })))
}

const urlCalled = () => (fetch as any).mock.calls[0][0]

afterEach(() => vi.unstubAllGlobals())

describe('getStarterQuestions', () => {
  it('sends no scope param for All documents', async () => {
    respond(200, { questions: [] })

    await getStarterQuestions(null)

    expect(urlCalled()).toBe('/starter-questions')
  })

  it('sends one scope param for one collection', async () => {
    respond(200, { questions: [] })

    await getStarterQuestions([{ id: 'col_A', name: 'A' }])

    expect(urlCalled()).toBe('/starter-questions?scope=col_A')
  })

  it('sends one scope param per collection', async () => {
    respond(200, { questions: [] })

    await getStarterQuestions([
      { id: 'col_A', name: 'A' },
      { id: 'col_B', name: 'B' },
    ])

    expect(urlCalled()).toBe('/starter-questions?scope=col_A&scope=col_B')
  })

  it('returns the parsed questions', async () => {
    respond(200, { questions: [q] })

    expect(await getStarterQuestions(null)).toEqual([q])
  })

  it('returns [] on a server error', async () => {
    respond(500, { detail: 'boom' })

    expect(await getStarterQuestions(null)).toEqual([])
  })

  it('returns [] when the request is rejected', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('offline'))))

    expect(await getStarterQuestions(null)).toEqual([])
  })

  it('returns [] when a 200 body has no questions', async () => {
    respond(200, {})

    expect(await getStarterQuestions(null)).toEqual([])
  })
})
