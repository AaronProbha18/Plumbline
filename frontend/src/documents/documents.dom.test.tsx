// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const doc = (id: string, title: string) => ({ document_id: id, title, connector: 'pdf', created_at: '2026-01-01T00:00:00Z' })

// A stateful stub of the documents API; an unknown request throws so a missed endpoint fails the test.
function stubApi(documents: ReturnType<typeof doc>[]) {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = new URL(url, 'http://x').pathname
    if (method === 'GET' && path === '/documents') return json(documents)
    if (method === 'POST' && path === '/documents') {
      documents.unshift(doc('doc_new', 'Uploaded Guide'))
      return json({ title: 'Uploaded Guide', chunks: 3 }, 201)
    }
    if (method === 'DELETE' && path.startsWith('/documents/')) {
      documents.splice(documents.findIndex((d) => `/documents/${d.document_id}` === path), 1)
      return new Response(null, { status: 204 })
    }
    if (method === 'GET' && path === '/conversations') return json([])
    if (method === 'GET' && path === '/unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (method === 'GET' && path === '/quality') return json({ state: 'not_measured', eval_command: 'x' })
    throw new Error(`unstubbed request: ${method} ${url}`)
  })
}

beforeEach(() => window.history.replaceState(null, '', '/app/documents'))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('upload adds the document to the list and the sidebar count', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  const user = userEvent.setup()
  render(<App />)
  expect((await screen.findAllByRole('link', { name: 'Documents (1)' })).length).toBeGreaterThan(0)

  await user.upload(
    screen.getByLabelText('Upload a PDF or Word document'),
    new File(['%PDF-1.4 synthetic'], 'guide.pdf', { type: 'application/pdf' }),
  )

  expect(await screen.findByText('Uploaded Guide')).toBeTruthy()
  expect(screen.getByText('Sample Policy')).toBeTruthy()
  expect((await screen.findAllByRole('link', { name: 'Documents (2)' })).length).toBeGreaterThan(0)
})

test('delete removes the document from the list and the sidebar count', async () => {
  stubApi([doc('doc_1', 'Sample Policy'), doc('doc_2', 'Old Notes')])
  const user = userEvent.setup()
  render(<App />)
  expect((await screen.findAllByRole('link', { name: 'Documents (2)' })).length).toBeGreaterThan(0)

  await user.click(screen.getByRole('button', { name: 'Delete Old Notes' }))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))

  expect(await screen.findByText('Sample Policy')).toBeTruthy()
  expect(screen.queryByText('Old Notes')).toBeNull()
  expect((await screen.findAllByRole('link', { name: 'Documents (1)' })).length).toBeGreaterThan(0)
})
