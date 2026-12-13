// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'
import { holdDelete } from '../toast/holdDelete'
import { SidebarDrawer } from './SidebarDrawer'

const json = (body: unknown) => new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })
const sse = (...events: [string, unknown][]) =>
  new Response(events.map(([name, data]) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`).join(''))
const routes: Record<string, () => Response> = {
  'GET /documents': () => json([{ document_id: 'doc_1', title: 'Sample Policy', connector: 'upload', collections: [], created_at: '2026-01-01T00:00:00Z' }]),
  'GET /conversations': () => json([]),
  'GET /unanswered': () => json({ items: [], counts: { open: 0, dismissed: 0 } }),
  'GET /quality': () => json({ state: 'not_measured', eval_command: 'x' }),
  'POST /chat': () => sse(['delta', { text: 'Stubbed answer.' }], ['done', { answer_id: 'ans_1' }]),
}
const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
  const route = routes[`${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`]
  if (init?.method === 'DELETE') return { ok: true, status: 204 }
  if (!route) throw new Error(`unstubbed request: ${init?.method ?? 'GET'} ${url}`)
  return route()
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  fetchMock.mockClear()
  window.localStorage.clear()
  window.history.replaceState(null, '', '/')
})

const logo = () => screen.getAllByRole('link', { name: 'Plumbline, new chat' })[0]

async function openChat() {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', fetchMock)
  const user = userEvent.setup()
  render(<App />)
  await user.type(await screen.findByLabelText('Ask a question about your documents'), 'Stubbed question?')
  await user.click(screen.getByRole('button', { name: 'Send message' }))
  expect(await screen.findByText('Stubbed answer.')).toBeTruthy()
  return user
}
const emptied = async () => {
  expect(screen.queryByText('Stubbed answer.')).toBeNull()
  expect(await screen.findByText('Ask about your documents')).toBeTruthy()
}

test('clicking the logo resets to an empty chat, including when the path is already /', async () => {
  const user = await openChat()
  expect(window.location.pathname).toMatch(/^\/(app\/chats\/.*)?$/)

  await user.click(logo())

  await emptied()
  expect(window.location.pathname).toBe('/')
})

test('clicking from another page opens an empty chat', async () => {
  const user = await openChat()
  await user.click(screen.getByRole('link', { name: /^Documents/ }))
  expect(window.location.pathname).toBe('/app/documents')

  await user.click(logo())

  expect(window.location.pathname).toBe('/')
  await emptied()
})

test('is one named tab stop, and Enter starts a new chat', async () => {
  const user = await openChat()
  const link = logo()
  expect(link.getAttribute('href')).toBe('/')
  expect(link.querySelector('img')?.getAttribute('alt')).toBe('')

  link.focus()
  await user.keyboard('{Enter}')

  await emptied()
})

test('a modified click leaves the chat untouched', async () => {
  await openChat()

  fireEvent.click(logo(), { ctrlKey: true })
  fireEvent.click(logo(), { shiftKey: true })
  fireEvent.click(logo(), { metaKey: true })
  fireEvent(logo(), new MouseEvent('click', { bubbles: true, cancelable: true, button: 1 }))

  expect(screen.getByText('Stubbed answer.')).toBeTruthy()
})

test('a held delete is sent at once, and the click never collapses the sidebar', async () => {
  const user = await openChat()
  act(() => holdDelete({ key: 'chat:cnv_9', url: '/conversations/cnv_9', title: 'Deleted', failedTitle: 'Failed', hide: () => {}, unhide: () => {} }))
  expect(fetchMock.mock.calls.filter(([, i]) => i?.method === 'DELETE')).toHaveLength(0)

  await user.click(logo())

  expect(fetchMock.mock.calls.filter(([, i]) => i?.method === 'DELETE').map(([u]) => u)).toEqual(['/conversations/cnv_9'])
  expect(screen.getByRole('button', { name: 'Collapse sidebar' })).toBeTruthy()
})

test('the logo link has the sidebar items focus-ring and hover classes, apart from the collapse button', async () => {
  await openChat()
  const classes = (el: HTMLElement) => new Set(el.className.split(/\s+/))
  const item = classes(screen.getByRole('link', { name: /^Documents/ }))
  const link = logo()

  for (const c of ['outline-none', 'hover:bg-muted', 'focus-visible:ring-3', 'focus-visible:ring-ring']) {
    expect(item.has(c)).toBe(true)
    expect(classes(link).has(c)).toBe(true)
  }
  expect(link.contains(screen.getByRole('button', { name: 'Collapse sidebar' }))).toBe(false)
})

test('collapsed, the logo is not a link', async () => {
  window.localStorage.setItem('plumbline.sidebar.collapsed', 'true')
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', fetchMock)
  render(<App />)
  await screen.findByLabelText('Ask a question about your documents')
  expect(screen.queryByRole('link', { name: 'Plumbline, new chat' })).toBeNull()
})

test('in the drawer, tapping the logo starts a new chat and closes the drawer', async () => {
  const onNewChat = vi.fn()
  const user = userEvent.setup()
  render(<SidebarDrawer page="chat" documentCount={0} unansweredCount={0} onNewChat={onNewChat} />)
  await user.click(screen.getByRole('button', { name: 'Open menu' }))

  await user.click(await screen.findByRole('link', { name: 'Plumbline, new chat' }))

  expect(onNewChat).toHaveBeenCalledOnce()
  await vi.waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
})
