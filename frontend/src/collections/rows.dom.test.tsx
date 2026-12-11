// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

type Ref = { id: string; name: string }
const hr: Ref = { id: 'col_hr', name: 'HR Policies' }
const onboarding: Ref = { id: 'col_on', name: 'Onboarding' }

// A stateful stub: documents carry their collections, membership calls change them, counts are derived.
function stubApi(opts: { failMembership?: boolean } = {}) {
  const all: Ref[] = [hr, onboarding]
  const doc = { document_id: 'doc_1', title: 'Leave Policy', connector: 'pdf', created_at: '2026-01-01T00:00:00Z', collections: [hr] as Ref[] }
  const calls: string[] = []
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = new URL(url, 'http://x').pathname
    if (method === 'GET' && path === '/documents') return json([doc])
    if (method === 'GET' && path === '/collections')
      return json(all.map((c) => ({ ...c, document_count: doc.collections.some((m) => m.id === c.id) ? 1 : 0 })))
    if (method === 'POST' && path === '/collections') {
      const created = { id: 'col_new', name: JSON.parse(String(init?.body)).name }
      all.push(created)
      return json({ ...created, document_count: 0 }, 201)
    }
    const member = /^\/collections\/([^/]+)\/documents\/doc_1$/.exec(path)
    if (member && (method === 'PUT' || method === 'DELETE')) {
      calls.push(`${method} ${path}`)
      if (opts.failMembership) return json({ detail: 'x' }, 500)
      const ref = all.find((c) => c.id === member[1])!
      doc.collections = method === 'PUT' ? [...doc.collections, ref] : doc.collections.filter((c) => c.id !== ref.id)
      return new Response(null, { status: 204 })
    }
    if (method === 'GET' && path === '/conversations') return json([])
    if (method === 'GET' && path === '/unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (method === 'GET' && path === '/quality') return json({ state: 'not_measured', eval_command: 'x' })
    throw new Error(`unstubbed request: ${method} ${url}`)
  })
  return calls
}

beforeEach(() => window.history.replaceState(null, '', '/app/documents'))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

const chips = async () => within(await screen.findByRole('list', { name: 'Collections of Leave Policy' }))

test('a row shows its collections as chips', async () => {
  stubApi()
  render(<App />)

  expect(await (await chips()).findByText('HR Policies')).toBeTruthy()
  expect((await chips()).queryByText('Onboarding')).toBeNull()
})

test('the row menu has a checkbox per collection and toggling it updates the chips and counts', async () => {
  const calls = stubApi()
  const user = userEvent.setup()
  render(<App />)
  await (await chips()).findByText('HR Policies')

  await user.click(screen.getByRole('button', { name: 'Collections for Leave Policy' }))
  const hrBox = await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ })
  const onBox = screen.getByRole('menuitemcheckbox', { name: /Onboarding/ })
  expect(hrBox.getAttribute('aria-checked')).toBe('true')
  expect(onBox.getAttribute('aria-checked')).toBe('false')

  await user.click(onBox)

  expect(await (await chips()).findByText('Onboarding')).toBeTruthy()
  expect(calls).toEqual(['PUT /collections/col_on/documents/doc_1'])
  const panel = screen.getByRole('navigation', { name: 'Collections' })
  expect(await within(panel).findByRole('button', { name: 'Onboarding, 1 document' })).toBeTruthy()
})

test('the menu works by keyboard: open with Enter, move with the arrows, toggle with Space', async () => {
  const calls = stubApi()
  const user = userEvent.setup()
  render(<App />)
  await (await chips()).findByText('HR Policies')

  screen.getByRole('button', { name: 'Collections for Leave Policy' }).focus()
  await user.keyboard('{Enter}')
  await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ })
  for (let i = 0; i < 4 && !document.activeElement?.textContent?.includes('Onboarding'); i++) await user.keyboard('{ArrowDown}')
  expect(document.activeElement?.textContent).toContain('Onboarding')
  await user.keyboard(' ')

  await waitFor(() => expect(calls).toEqual(['PUT /collections/col_on/documents/doc_1']))
})

test('unchecking removes the document from the collection', async () => {
  const calls = stubApi()
  const user = userEvent.setup()
  render(<App />)
  await (await chips()).findByText('HR Policies')

  await user.click(screen.getByRole('button', { name: 'Collections for Leave Policy' }))
  await user.click(await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ }))

  await waitFor(() => expect(screen.queryByRole('list', { name: 'Collections of Leave Policy' })).toBeNull())
  expect(calls).toEqual(['DELETE /collections/col_hr/documents/doc_1'])
})

test('a failed toggle is an error toast with Try again', async () => {
  stubApi({ failMembership: true })
  const user = userEvent.setup()
  render(<App />)
  await (await chips()).findByText('HR Policies')

  await user.click(screen.getByRole('button', { name: 'Collections for Leave Policy' }))
  await user.click(await screen.findByRole('menuitemcheckbox', { name: /Onboarding/ }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't add 'Leave Policy' to 'Onboarding'")
  expect(screen.getByRole('button', { name: 'Try again', hidden: true })).toBeTruthy()
})

test('New collection in the row menu creates it and adds the document', async () => {
  const calls = stubApi()
  const user = userEvent.setup()
  render(<App />)
  await (await chips()).findByText('HR Policies')

  await user.click(screen.getByRole('button', { name: 'Collections for Leave Policy' }))
  await user.click(await screen.findByRole('menuitem', { name: 'New collection' }))
  await user.type(await screen.findByLabelText('Collection name'), 'Legal')
  await user.click(screen.getByRole('button', { name: 'Create' }))

  expect(await (await chips()).findByText('Legal')).toBeTruthy()
  expect(calls).toEqual(['PUT /collections/col_new/documents/doc_1'])
})
