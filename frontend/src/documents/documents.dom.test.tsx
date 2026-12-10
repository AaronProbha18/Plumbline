// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const doc = (id: string, title: string) => ({ document_id: id, title, connector: 'pdf', created_at: '2026-01-01T00:00:00Z', collections: [] as { id: string; name: string }[] })

// A stateful stub of the documents API; an unknown request throws so a missed endpoint fails the test.
function stubApi(documents: ReturnType<typeof doc>[], collections: { id: string; name: string; document_count: number }[] = [], connectors: unknown[] | null = null) {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = new URL(url, 'http://x').pathname
    if (method === 'GET' && path === '/documents') return json(documents)
    if (method === 'GET' && path === '/connectors') return connectors ? json(connectors) : json({}, 500)
    const uploaded = init?.body instanceof FormData ? init.body.get('file') : null
    if (path === '/documents' && uploaded instanceof File && uploaded.name.endsWith('.txt')) {
      return json({ detail: "unsupported file type '.txt'; supported: .docx, .pdf" }, 415)
    }
    if (method === 'POST' && path === '/documents') {
      documents.unshift(doc('doc_new', 'Uploaded Guide'))
      return json({ title: 'Uploaded Guide', chunks: 3 }, 201)
    }
    if (method === 'DELETE' && path.startsWith('/documents/')) {
      documents.splice(documents.findIndex((d) => `/documents/${d.document_id}` === path), 1)
      return new Response(null, { status: 204 })
    }
    if (method === 'GET' && path === '/collections') return json(collections)
    if (method === 'GET' && path === '/conversations') return json([])
    if (method === 'GET' && path === '/unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (method === 'GET' && path === '/quality') return json({ state: 'not_measured', eval_command: 'x' })
    throw new Error(`unstubbed request: ${method} ${url}`)
  }))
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

test('the collections panel filters the list and announces the current collection', async () => {
  const hr = { id: 'col_hr', name: 'HR Policies' }
  const inHr = { ...doc('doc_1', 'Leave Policy'), collections: [hr] }
  stubApi([inHr, doc('doc_2', 'Loose Notes')], [{ ...hr, document_count: 1 }])
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  expect(within(panel).getByRole('button', { name: 'All documents, 2 documents' }).getAttribute('aria-current')).toBe('true')

  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))

  expect(screen.getByText('Leave Policy')).toBeTruthy()
  expect(screen.queryByText('Loose Notes')).toBeNull()
  expect(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }).getAttribute('aria-current')).toBe('true')
  expect(within(panel).getByRole('status').textContent).toBe('Showing HR Policies')

  await user.click(within(panel).getByRole('button', { name: 'Unsorted, 1 document' }))

  expect(screen.getByText('Loose Notes')).toBeTruthy()
  expect(screen.queryByText('Leave Policy')).toBeNull()
  expect(within(panel).getByRole('status').textContent).toBe('Showing Unsorted')
})

test('the panel buttons are reachable by keyboard', async () => {
  stubApi([doc('doc_1', 'Loose Notes')], [{ id: 'col_hr', name: 'HR Policies', document_count: 0 }])
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  const hr = within(panel).getByRole('button', { name: 'HR Policies, 0 documents' })

  hr.focus()
  await user.keyboard('{Enter}')

  expect(hr.getAttribute('aria-current')).toBe('true')
  expect(screen.getByText('No documents in HR Policies yet. Add them from All documents with the collection button.')).toBeTruthy()
})

test('the type filter shows counts, marks the pressed button and filters the list', async () => {
  stubApi([doc('doc_1', 'Sample Policy'), { ...doc('doc_2', 'Old Notes'), connector: 'docx' }])
  const user = userEvent.setup()
  render(<App />)
  const group = await screen.findByRole('group', { name: 'Filter by type' })
  expect(within(group).getByRole('button', { name: 'All 2' }).getAttribute('aria-pressed')).toBe('true')

  await user.click(within(group).getByRole('button', { name: 'Word 1' }))

  expect(within(group).getByRole('button', { name: 'Word 1' }).getAttribute('aria-pressed')).toBe('true')
  expect(within(group).getByRole('button', { name: 'All 2' }).getAttribute('aria-pressed')).toBe('false')
  expect(screen.getByText('Old Notes')).toBeTruthy()
  expect(screen.queryByText('Sample Policy')).toBeNull()
})

test('the type counts follow the selected collection and ignore the search query', async () => {
  const hr = { id: 'col_hr', name: 'HR Policies' }
  const docs = [{ ...doc('doc_1', 'Leave Policy'), collections: [hr] }, doc('doc_2', 'Notes A'), doc('doc_3', 'Notes B'), doc('doc_4', 'Notes C')]
  stubApi(docs, [{ ...hr, document_count: 1 }])
  const user = userEvent.setup()
  render(<App />)
  const group = await screen.findByRole('group', { name: 'Filter by type' })
  const panel = screen.getByRole('navigation', { name: 'Collections' })
  const counts = () => within(group).getAllByRole('button').map((b) => b.textContent)

  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 1 document' }))
  expect(counts()).toEqual(['All 1', 'PDF 1', 'Word 0'])

  await user.click(within(panel).getByRole('button', { name: 'Unsorted, 3 documents' }))
  expect(counts()).toEqual(['All 3', 'PDF 3', 'Word 0'])

  await user.click(within(panel).getByRole('button', { name: 'All documents, 4 documents' }))
  expect(counts()).toEqual(['All 4', 'PDF 4', 'Word 0'])

  await user.type(screen.getByRole('searchbox'), 'Leave')
  expect(counts()).toEqual(['All 4', 'PDF 4', 'Word 0'])
})

test('a search with no results says so and Clear search empties the search', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  const user = userEvent.setup()
  render(<App />)
  const search = (await screen.findByRole('searchbox')) as HTMLInputElement

  await user.type(search, 'zzz')

  expect(screen.getByText('No documents match.')).toBeTruthy()
  expect(screen.queryByText(/No documents in/)).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Clear search' }))

  expect(search.value).toBe('')
  expect(screen.getByText('Sample Policy')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Clear search' })).toBeNull()
})

test('a search inside an empty collection says no documents match, not that the collection is empty', async () => {
  stubApi([doc('doc_1', 'Loose Notes')], [{ id: 'col_hr', name: 'HR Policies', document_count: 0 }])
  const user = userEvent.setup()
  render(<App />)
  const panel = await screen.findByRole('navigation', { name: 'Collections' })
  await user.click(within(panel).getByRole('button', { name: 'HR Policies, 0 documents' }))

  await user.type(screen.getByRole('searchbox'), 'zzz')

  expect(screen.getByText('No documents match.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Clear search' })).toBeTruthy()
})

test('an unsupported upload shows the file name and the connector types inline, not the backend detail', async () => {
  stubApi([doc('doc_1', 'Sample Policy')], [], [{ name: 'pdf', extensions: ['.pdf'] }, { name: 'docx', extensions: ['.docx'] }])
  const user = userEvent.setup({ applyAccept: false })
  render(<App />)
  await screen.findByText('Sample Policy')
  await waitFor(() => expect(fetch).toHaveBeenCalledWith('/connectors'))
  await new Promise((r) => setTimeout(r, 0)) // let the list land in state

  await user.upload(screen.getByLabelText('Upload a PDF or Word document'), new File(['x'], 'notes.txt', { type: 'text/plain' }))

  expect(await screen.findByText("notes.txt wasn't added. Plumbline reads .docx and .pdf files.")).toBeTruthy()
  expect(screen.queryByText(/unsupported file type/)).toBeNull()
})

test('an unsupported upload falls back to PDF and Word (.docx) while the connector list is not loaded', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  const user = userEvent.setup({ applyAccept: false })
  render(<App />)
  await screen.findByText('Sample Policy')

  await user.upload(screen.getByLabelText('Upload a PDF or Word document'), new File(['x'], 'notes.txt', { type: 'text/plain' }))

  expect(await screen.findByText("notes.txt wasn't added. Plumbline reads PDF and Word (.docx) files.")).toBeTruthy()
})

test('there is one upload entry: the Upload button opens the only file input, and no second picker is shown', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Sample Policy')
  const input = screen.getByLabelText('Upload a PDF or Word document') as HTMLInputElement
  const open = vi.spyOn(input, 'click')

  // Keyboard only: Tab reaches the header button, Enter opens the picker. The input is not a tab stop of its own.
  const button = screen.getByRole('button', { name: 'Upload' })
  await user.tab()
  while (document.activeElement !== button && document.activeElement !== document.body) await user.tab()
  expect(document.activeElement).toBe(button)
  await user.keyboard('{Enter}')

  expect(open).toHaveBeenCalledTimes(1)
  expect(document.querySelectorAll('input[type="file"]')).toHaveLength(1)
  expect(screen.queryByText('Browse files')).toBeNull()
  expect(input.tabIndex).toBe(-1)
})

test('dropping a file on the strip uploads it like the picker does', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  render(<App />)
  await screen.findByText('Sample Policy')
  const strip = screen.getByText(/Drop a PDF or Word document here/)

  fireEvent.drop(strip, { dataTransfer: { files: [new File(['%PDF-1.4 synthetic'], 'guide.pdf', { type: 'application/pdf' })] } })

  expect(await screen.findByText('Uploaded Guide')).toBeTruthy()
  expect(screen.getByText('Sample Policy')).toBeTruthy()
})

test('dropping a rejected type shows exactly the error the picker shows, with and without the connector list', async () => {
  const exts = [{ name: 'pdf', extensions: ['.pdf'] }, { name: 'docx', extensions: ['.docx'] }]
  const bad = () => new File(['x'], 'notes.txt', { type: 'text/plain' })
  const shown = async (how: 'pick' | 'drop') => {
    stubApi([doc('doc_1', 'Sample Policy')], [], exts)
    const user = userEvent.setup({ applyAccept: false })
    render(<App />)
    await screen.findByText('Sample Policy')
    await waitFor(() => expect(fetch).toHaveBeenCalledWith('/connectors'))
    await new Promise((r) => setTimeout(r, 0)) // let the list land in state
    if (how === 'pick') await user.upload(screen.getByLabelText('Upload a PDF or Word document'), bad())
    else fireEvent.drop(screen.getByText(/Drop a PDF or Word document here/), { dataTransfer: { files: [bad()] } })
    const message = (await screen.findByText(/notes\.txt wasn't added/)).textContent
    cleanup()
    vi.unstubAllGlobals()
    return message
  }

  const picked = await shown('pick')

  expect(picked).toBe("notes.txt wasn't added. Plumbline reads .docx and .pdf files.")
  expect(await shown('drop')).toBe(picked)
})

// "Duplicate upload feedback" (chat-ui spec): an already-indexed file says so, whichever way it arrives.
test('an already-indexed file says it is already indexed, from the drop strip and from the Upload button', async () => {
  stubApi([doc('doc_1', 'Sample Policy')])
  const inner = fetch
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) =>
    init?.method === 'POST' && new URL(url, 'http://x').pathname === '/documents' ? json({ title: 'Sample Policy', chunks: 3 }, 200) : inner(url, init),
  )
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Sample Policy', { selector: 'span' })
  const file = () => new File(['%PDF-1.4 synthetic'], 'policy.pdf', { type: 'application/pdf' })

  fireEvent.drop(screen.getByText(/Drop a PDF or Word document here/), { dataTransfer: { files: [file()] } })
  expect(await screen.findByText('"Sample Policy" is already indexed.')).toBeTruthy()

  // Clear the message by uploading through the button's input, then check it appears again.
  await user.upload(screen.getByLabelText('Upload a PDF or Word document'), new File(['x'], 'other.pdf', { type: 'application/pdf' }))
  expect(await screen.findByText('"Sample Policy" is already indexed.')).toBeTruthy()
})
