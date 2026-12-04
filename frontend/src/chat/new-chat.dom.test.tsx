// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown) => new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })
const sse = (...events: [string, unknown][]) =>
  new Response(events.map(([name, data]) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`).join(''))

// Routes by method and path; an unknown request throws so a missed endpoint fails the test.
const routes: Record<string, () => Response> = {
  'GET /documents': () => json([{ document_id: 'doc_1', title: 'Sample Policy', connector: 'upload', created_at: '2026-01-01T00:00:00Z' }]),
  'GET /conversations': () => json([]),
  'GET /unanswered': () => json({ items: [], counts: { open: 0, dismissed: 0 } }),
  'GET /quality': () => json({ state: 'not_measured', eval_command: 'x' }),
  'POST /chat': () => sse(['delta', { text: 'Stubbed answer.' }], ['done', { answer_id: 'ans_1' }]),
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('New chat empties the thread', async () => {
  // jsdom has no ResizeObserver, which the thread viewport needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const route = routes[`${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`]
    if (!route) throw new Error(`unstubbed request: ${init?.method ?? 'GET'} ${url}`)
    return route()
  })
  const user = userEvent.setup()
  render(<App />)

  await user.type(await screen.findByLabelText('Ask a question about your documents'), 'Stubbed question?')
  await user.click(screen.getByRole('button', { name: 'Send message' }))
  expect(await screen.findByText('Stubbed answer.')).toBeTruthy()

  await user.click(screen.getAllByRole('button', { name: 'New chat' })[0])

  expect(screen.queryByText('Stubbed answer.')).toBeNull()
  expect(screen.queryByText('Stubbed question?')).toBeNull()
  expect(await screen.findByText('Ask about your documents')).toBeTruthy()
})
