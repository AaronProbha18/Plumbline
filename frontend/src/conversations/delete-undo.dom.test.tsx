// @vitest-environment jsdom
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'

vi.setConfig({ testTimeout: 15_000 }) // renders the whole App; the first render is slow when many test files run at once

const json = (body: unknown) => new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })
const chats = [
  { conversation_id: 'cnv_1', title: 'Alpha notes', updated_at: '2026-01-02T00:00:00Z' },
  { conversation_id: 'cnv_2', title: 'Beta notes', updated_at: '2026-01-01T00:00:00Z' },
]
const routes: Record<string, () => Response> = {
  'GET /documents': () => json([{ document_id: 'doc_1', title: 'Sample Policy', connector: 'upload', created_at: '2026-01-01T00:00:00Z' }]),
  'GET /conversations': () => json(chats),
  'GET /conversations/cnv_1': () => json({ ...chats[0], scope: null, turns: [] }),
  'GET /unanswered': () => json({ items: [], counts: { open: 0, dismissed: 0 } }),
  'GET /quality': () => json({ state: 'not_measured', eval_command: 'x' }),
  'DELETE /conversations/cnv_1': () => new Response(null, { status: 204 }),
  'DELETE /conversations/cnv_2': () => new Response(null, { status: 204 }),
}
const requests: string[] = []

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
  requests.length = 0
})

function open(path: string) {
  window.history.replaceState(null, '', path)
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`
    requests.push(key)
    const route = routes[key]
    if (!route) throw new Error(`unstubbed request: ${key}`)
    return route()
  })
  render(<App />)
}
const links = (title: string) => screen.queryAllByRole('link', { name: title })

async function deleteChat(user: ReturnType<typeof userEvent.setup>, title: string) {
  await user.click((await screen.findAllByRole('button', { name: `Delete ${title}` }))[0])
  await user.click(within(screen.getAllByRole('group', { name: `Delete ${title}` })[0]).getByRole('button', { name: 'Delete' }))
}

test('deleting another chat hides it at once, with a toast and Undo, and leaves the open chat alone', async () => {
  const user = userEvent.setup()
  open('/')
  await screen.findAllByRole('link', { name: 'Beta notes' })

  await deleteChat(user, 'Beta notes')

  expect(links('Beta notes')).toHaveLength(0)
  expect(links('Alpha notes').length).toBeGreaterThan(0)
  expect(screen.getByText("Deleted 'Beta notes'")).toBeTruthy()
  expect(window.location.pathname).toBe('/')
  expect(requests.filter((r) => r.startsWith('DELETE'))).toEqual([])

  await user.click(screen.getByRole('button', { name: 'Undo' }))

  expect(links('Beta notes').length).toBeGreaterThan(0)
  expect(requests.filter((r) => r.startsWith('DELETE'))).toEqual([])
})

test('deleting the open chat moves to a new chat when the toast shows, and Undo returns to it', async () => {
  const user = userEvent.setup()
  open('/app/chats/cnv_1')
  await screen.findAllByRole('link', { name: 'Alpha notes' })

  await deleteChat(user, 'Alpha notes')

  expect(links('Alpha notes')).toHaveLength(0)
  expect(window.location.pathname).toBe('/')
  expect(await screen.findByText('Ask about your documents')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Undo' })).toBeTruthy() // the move did not send the delete
  expect(requests.filter((r) => r.startsWith('DELETE'))).toEqual([])

  await user.click(screen.getByRole('button', { name: 'Undo' }))

  expect(window.location.pathname).toBe('/app/chats/cnv_1')
  expect(links('Alpha notes').length).toBeGreaterThan(0)
  expect(requests.filter((r) => r.startsWith('DELETE'))).toEqual([])
})

test('closing the toast sends the delete for the chat that was deleted', async () => {
  const user = userEvent.setup()
  open('/')
  await screen.findAllByRole('link', { name: 'Beta notes' })
  await deleteChat(user, 'Beta notes')

  await user.click(screen.getByRole('button', { name: 'Dismiss' }))

  expect(requests.filter((r) => r.startsWith('DELETE'))).toEqual(['DELETE /conversations/cnv_2'])
  expect(links('Beta notes')).toHaveLength(0)
})
