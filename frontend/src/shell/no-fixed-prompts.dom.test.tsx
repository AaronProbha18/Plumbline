// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'

// The old fixed welcome prompts (title, caption and prompt text), from the removed `generic` and `sampleConfig`.
const OLD_PROMPTS = [
  'Summarise',
  'the main points of my documents',
  'key dates and deadlines',
  'What key dates or deadlines do my documents mention?',
  'a term used in my documents',
  'Which technical terms do my documents use, and what do they mean?',
  'the sample returns policy',
  'What is the returns policy?',
]

const json = (body: unknown) => new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('no fixed prompt appears before or after the sample documents are indexed', async () => {
  // jsdom has no ResizeObserver, which the thread viewport needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  let indexed = false
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const route = `${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`
    if (route === 'POST /documents/samples') {
      indexed = true
      return json({ indexed: ['a.pdf'] })
    }
    if (route === 'GET /documents') {
      return json(indexed ? [{ document_id: 'doc_1', title: 'Returns Policy', connector: 'pdf', created_at: '2026-01-01T00:00:00Z', collections: [] }] : [])
    }
    if (route === 'GET /conversations') return json([])
    if (route === 'GET /unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (route === 'GET /quality') return json({ state: 'not_measured', eval_command: 'x' })
    if (route === 'GET /collections') return json([])
    if (route === 'GET /starter-questions') return json({ questions: [{ question: 'Synthetic starter?', document_id: 'doc_1', document_title: 'Returns Policy' }] })
    throw new Error(`unstubbed request: ${route}`)
  })
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByText('Try the sample documents'))
  expect(indexed).toBe(true)
  await vi.waitFor(() => expect(screen.queryByText('Try the sample documents')).toBeNull())
  await screen.findByText('Ask about your documents')
  await screen.findByText('Synthetic starter?') // the suggestions have rendered, so a fixed prompt would show too

  for (const text of OLD_PROMPTS) expect(document.body.textContent).not.toContain(text)
})
