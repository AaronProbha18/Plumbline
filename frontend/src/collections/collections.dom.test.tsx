// @vitest-environment jsdom
import { act, cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'
import { toasts } from '../toast/useToast'
import { heldIds, setHeld } from './held'

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

type Col = { id: string; name: string; document_count: number }
const hr: Col = { id: 'col_hr', name: 'HR Policies', document_count: 1 }
const leave = {
  document_id: 'doc_1',
  title: 'Leave Policy',
  connector: 'pdf',
  created_at: '2026-01-01T00:00:00Z',
  collections: [{ id: 'col_hr', name: 'HR Policies' }],
}

// A stateful stub of the collections API. `fail` forces the status of the next collections write.
function stubApi(collections: Col[], fail?: { status: number }) {
  const calls: string[] = []
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = new URL(url, 'http://x').pathname
    if (method === 'GET' && path === '/documents') return json([leave])
    if (method === 'GET' && path === '/collections') return json(collections)
    if (path.startsWith('/collections') && method !== 'GET') {
      calls.push(`${method} ${path}`)
      if (fail) return json({ detail: 'x' }, fail.status)
      if (method === 'POST') {
        const created = { id: 'col_new', name: JSON.parse(String(init?.body)).name, document_count: 0 }
        collections.push(created)
        return json(created, 201)
      }
      const target = collections.find((c) => path === `/collections/${c.id}`)!
      if (method === 'PATCH') {
        target.name = JSON.parse(String(init?.body)).name
        return json(target)
      }
      collections.splice(collections.indexOf(target), 1)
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
  setHeld(hr.id, false) // held state is module-level and outlives a test
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('New collection adds it to the panel and selects it', async () => {
  stubApi([{ ...hr }])
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  await user.click(screen.getByRole('button', { name: 'New collection' }))
  await user.type(screen.getByLabelText('Collection name'), 'Onboarding')
  await user.click(screen.getByRole('button', { name: 'Create' }))

  const panel = screen.getByRole('navigation', { name: 'Collections' })
  const created = await within(panel).findByRole('button', { name: 'Onboarding, 0 documents' })
  expect(created.getAttribute('aria-current')).toBe('true')
  expect(screen.queryByLabelText('Collection name')).toBeNull()
})

test.each([
  [409, 'A collection with this name already exists.'],
  [422, 'The name must be 1 to 100 characters.'],
])('a %s on create shows its message inline and keeps the form', async (status, message) => {
  stubApi([{ ...hr }], { status })
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  await user.click(screen.getByRole('button', { name: 'New collection' }))
  await user.type(screen.getByLabelText('Collection name'), 'x')
  await user.click(screen.getByRole('button', { name: 'Create' }))

  expect((await screen.findAllByText(message)).length).toBeGreaterThan(0)
  expect(screen.getByLabelText('Collection name')).toBeTruthy()
})

test('a server error on create is an error toast with Try again, and keeps the form', async () => {
  stubApi([{ ...hr }], { status: 500 })
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  await user.click(screen.getByRole('button', { name: 'New collection' }))
  await user.type(screen.getByLabelText('Collection name'), 'x')
  await user.click(screen.getByRole('button', { name: 'Create' }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't create 'x'")
  expect(screen.getByRole('button', { name: 'Try again', hidden: true })).toBeTruthy()
  expect(screen.getByLabelText('Collection name')).toBeTruthy()
  act(() => toasts.dismiss('collection-save-failed'))
})

test('creating a collection shows a success toast', async () => {
  stubApi([{ ...hr }])
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  await user.click(screen.getByRole('button', { name: 'New collection' }))
  await user.type(screen.getByLabelText('Collection name'), 'Onboarding')
  await user.click(screen.getByRole('button', { name: 'Create' }))

  expect(await screen.findByText("Created 'Onboarding'")).toBeTruthy()
})

test('Rename updates the panel and the chips on the rows', async () => {
  const collections = [{ ...hr }]
  stubApi(collections)
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))

  await user.click(screen.getByRole('button', { name: 'Rename HR Policies' }))
  const input = screen.getByLabelText('New name') as HTMLInputElement
  expect(input.value).toBe('HR Policies')
  await user.clear(input)
  await user.type(input, 'People')
  await user.click(screen.getByRole('button', { name: 'Save' }))

  expect(await within(panel).findByRole('button', { name: 'People, 1 document' })).toBeTruthy()
  expect(screen.getByText("Renamed 'HR Policies' to 'People'")).toBeTruthy()
})

test('Delete asks first, then hides the collection with an Undo toast, and sends the delete when the toast closes', async () => {
  const collections = [{ ...hr }]
  const calls = stubApi(collections)
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))

  await user.click(screen.getByRole('button', { name: 'Delete HR Policies' }))
  await user.click(await screen.findByRole('button', { name: 'Cancel' }))
  expect(calls).toEqual([])

  await user.click(screen.getByRole('button', { name: 'Delete HR Policies' }))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))

  expect(calls).toEqual([]) // held
  expect(await within(panel).findByRole('button', { name: 'All documents, 1 document' })).toBeTruthy()
  expect(within(panel).queryByRole('button', { name: /HR Policies/ })).toBeNull()
  expect(screen.getByText('Leave Policy')).toBeTruthy()
  expect(screen.getByText("Deleted 'HR Policies'")).toBeTruthy()

  await user.click(screen.getByRole('button', { name: 'Dismiss' }))

  await vi.waitFor(() => expect(calls).toEqual(['DELETE /collections/col_hr']))
})

test('Undo brings the collection back, selected, and sends nothing', async () => {
  const collections = [{ ...hr }]
  const calls = stubApi(collections)
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))
  await user.click(screen.getByRole('button', { name: 'Delete HR Policies' }))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))

  await user.click(screen.getByRole('button', { name: 'Undo' }))

  expect(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }).getAttribute('aria-current')).toBe('true')
  expect(calls).toEqual([])
})

async function holdHr(user: ReturnType<typeof userEvent.setup>) {
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))
  await user.click(screen.getByRole('button', { name: 'Delete HR Policies' }))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))
  return panel
}

test('a held collection leaves the chips on the rows, and a document in no other collection counts as Unsorted until Undo', async () => {
  stubApi([{ ...hr }])
  const user = userEvent.setup()
  render(<App />)
  const panel = await holdHr(user)

  await user.click(within(panel).getByRole('button', { name: /^Unsorted/ }))
  expect(within(panel).getByRole('button', { name: 'Unsorted, 1 document' })).toBeTruthy()
  expect(screen.queryByRole('list', { name: 'Collections of Leave Policy' })).toBeNull()
  expect(screen.getByText('Leave Policy')).toBeTruthy()

  await user.click(screen.getByRole('button', { name: 'Undo' }))

  expect(within(panel).getByRole('button', { name: 'Unsorted, 0 documents' })).toBeTruthy()
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))
  expect(within(screen.getByRole('list', { name: 'Collections of Leave Policy' })).getByText('HR Policies')).toBeTruthy()
})

test('the held store lets go of a collection after Undo, after a confirmed send, and after a failed send', async () => {
  const user = userEvent.setup()
  // Undo
  stubApi([{ ...hr }])
  const first = render(<App />)
  await holdHr(user)
  expect([...heldIds()]).toEqual(['col_hr'])
  await user.click(screen.getByRole('button', { name: 'Undo' }))
  expect([...heldIds()]).toEqual([])
  first.unmount()
  cleanup()

  // confirmed send: the list reloads without it
  const collections = [{ ...hr }]
  stubApi(collections)
  render(<App />)
  await holdHr(user)
  await user.click(screen.getByRole('button', { name: 'Dismiss' }))
  await vi.waitFor(() => expect([...heldIds()]).toEqual([]))
  cleanup()

  // failed send: unhidden
  stubApi([{ ...hr }], { status: 500 })
  render(<App />)
  await holdHr(user)
  await user.click(screen.getByRole('button', { name: 'Dismiss' }))
  await vi.waitFor(() => expect([...heldIds()]).toEqual([]))
})

test('a held delete leaves the chat scope, and Undo puts the selection back', async () => {
  stubApi([{ ...hr }])
  const user = userEvent.setup()
  window.history.replaceState(null, '', '/')
  render(<App />)
  await user.click(await screen.findByRole('button', { name: 'Search scope: All documents' }))
  await user.click(await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ }))
  await user.keyboard('{Escape}')
  expect(screen.getByRole('button', { name: 'Search scope: HR Policies' })).toBeTruthy()
  await user.click(screen.getAllByRole('link', { name: /Documents/ })[0])
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))

  await user.click(screen.getByRole('button', { name: 'Delete HR Policies' }))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))

  // the chat page is mounted but hidden meanwhile
  expect(screen.getByRole('button', { name: 'Search scope: All documents', hidden: true })).toBeTruthy()

  await user.click(screen.getByRole('button', { name: 'Undo' }))

  expect(screen.getByRole('button', { name: 'Search scope: HR Policies', hidden: true })).toBeTruthy()
})

test('Rename and Delete are offered only for a real collection', async () => {
  stubApi([{ ...hr }])
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  expect(screen.queryByRole('button', { name: /^Rename/ })).toBeNull()
  expect(screen.queryByRole('button', { name: /^Delete HR/ })).toBeNull()
})

test('an upload with a collection selected sends collection_id and refreshes the list and counts', async () => {
  const collections = [{ ...hr }]
  const bodies: FormData[] = []
  const docs = [leave]
  stubApi(collections)
  const inner = globalThis.fetch
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const path = new URL(url, 'http://x').pathname
    if ((init?.method ?? 'GET') === 'POST' && path === '/documents') {
      bodies.push(init!.body as FormData)
      collections[0].document_count = 2
      docs.push({ ...leave, document_id: 'doc_2', title: 'Uploaded Guide' })
      return json({ title: 'Uploaded Guide', chunks: 3 }, 201)
    }
    if ((init?.method ?? 'GET') === 'GET' && path === '/documents') return json(docs)
    return inner(url, init)
  })
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))

  await user.upload(
    screen.getByLabelText('Upload a PDF or Word document'),
    new File(['%PDF-1.4 synthetic'], 'guide.pdf', { type: 'application/pdf' }),
  )

  expect(await screen.findByText('Uploaded Guide')).toBeTruthy()
  expect(bodies[0].get('collection_id')).toBe('col_hr')
  expect(await within(panel).findByRole('button', { name: 'HR Policies, 2 documents' })).toBeTruthy()
})

test('an upload with All documents selected sends no collection_id', async () => {
  const bodies: FormData[] = []
  stubApi([{ ...hr }])
  const inner = globalThis.fetch
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if ((init?.method ?? 'GET') === 'POST' && new URL(url, 'http://x').pathname === '/documents') {
      bodies.push(init!.body as FormData)
      return json({ title: 'X', chunks: 1 }, 201)
    }
    return inner(url, init)
  })
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('navigation', { name: 'Collections' })

  await user.upload(
    screen.getByLabelText('Upload a PDF or Word document'),
    new File(['%PDF-1.4 synthetic'], 'guide.pdf', { type: 'application/pdf' }),
  )

  await screen.findByText("Added 'guide.pdf'")
  expect(bodies[0].has('collection_id')).toBe(false)
})
