// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const doc = { document_id: 'doc_1', title: 'Sample Policy', connector: 'upload', created_at: '2026-01-01T00:00:00Z', collections: [] }
const SAVED = {
  conversation_id: 'conv_1',
  title: 'Refund window',
  scope: [{ id: 'col_hr', name: 'HR Policies' }],
  turns: [{ answer_id: 'ans_1', question: 'Refund window?', answer: 'Fourteen days.', abstained: false, scope: null, citations: [] }],
}

/** A stateful stub of the API around delete-everything; an unknown request throws so a missed endpoint fails the test. */
function stubApi({ failDelete = false } = {}) {
  const calls: string[] = []
  let deleted = false
  let documentsDeleted = false
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`
    calls.push(key)
    if (key === 'POST /data/delete-everything') {
      if (failDelete) return json({ detail: 'internal at /srv/x' }, 500)
      deleted = true
      documentsDeleted = JSON.parse(init?.body as string).include_documents
      return json({ conversations: 1, answers: 1, feedback: 0, unanswered_questions: 0, jobs: 0, documents: documentsDeleted ? 1 : 0 })
    }
    if (key === 'GET /documents') return json(documentsDeleted ? [] : [doc])
    if (key === 'GET /conversations') return json(deleted ? [] : [{ conversation_id: 'conv_1', title: 'Refund window', updated_at: '2026-11-02T10:00:00Z' }])
    if (key === 'GET /conversations/conv_1') return json(SAVED)
    if (key === 'GET /unanswered') return json({ items: [], counts: { open: deleted ? 0 : 2, dismissed: 0 } })
    if (key === 'GET /collections') return json([{ id: 'col_hr', name: 'HR Policies', document_count: documentsDeleted ? 0 : 1 }])
    if (key === 'GET /quality') return json({ state: 'not_measured', eval_command: 'x' })
    throw new Error(`unstubbed request: ${key}`)
  })
  return { count: (key: string) => calls.filter((c) => c === key).length }
}

const SLOW = 20_000 // the whole app, a dialog and typing: slow on a busy machine

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

async function deleteFromSettings(user: ReturnType<typeof userEvent.setup>, includeDocuments: boolean) {
  await user.click(screen.getAllByRole('link', { name: 'Settings' })[0])
  expect(window.location.pathname).toBe('/app/settings')
  if (includeDocuments) await user.click(screen.getByRole('checkbox', { name: 'Also delete documents' }))
  await user.click(screen.getByRole('button', { name: 'Delete everything' }))
  const dialog = await screen.findByRole('alertdialog')
  await user.type(within(dialog).getByRole('textbox'), 'delete everything')
  await user.click(within(dialog).getByRole('button', { name: 'Delete everything' }))
}

test('after deleting history from a saved chat: success message, empty new chat, All documents, lists refreshed', async () => {
  const api = stubApi()
  window.history.replaceState(null, '', '/app/chats/conv_1')
  const user = userEvent.setup()
  render(<App />)
  expect(await screen.findByText('Fourteen days.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Search scope: HR Policies' })).toBeTruthy()

  await deleteFromSettings(user, false)

  expect(await screen.findByText('Your history was deleted.')).toBeTruthy()
  expect(window.location.pathname).toBe('/')
  expect(screen.queryByText('Fourteen days.')).toBeNull()
  expect(await screen.findByText('Ask about your documents')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Search scope: All documents' })).toBeTruthy()
  await waitFor(() => expect(api.count('GET /conversations')).toBe(2)) // the Chats list was refetched
  await waitFor(() => expect(screen.queryByText('Refund window')).toBeNull())
  expect(api.count('GET /documents')).toBe(1) // documents were kept, so not refetched
  expect(screen.getAllByText('Unanswered (0)').length).toBeGreaterThan(0)
}, SLOW)

test('after deleting documents too: the message says so, documents are refetched and the first-run screen returns', async () => {
  const api = stubApi()
  const user = userEvent.setup()
  render(<App />)
  expect(await screen.findByText('Ask about your documents')).toBeTruthy()

  await deleteFromSettings(user, true)

  expect(await screen.findByText('Your history and documents were deleted.')).toBeTruthy()
  await waitFor(() => expect(api.count('GET /documents')).toBe(2))
  expect(await screen.findByText('Ask questions about your documents')).toBeTruthy()
  expect(screen.getAllByText('Documents (0)').length).toBeGreaterThan(0)
}, SLOW)

test('the success message can be dismissed', async () => {
  stubApi()
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Ask about your documents')
  await deleteFromSettings(user, false)
  await screen.findByText('Your history was deleted.')

  await user.click(screen.getByRole('button', { name: 'Dismiss' }))

  expect(screen.queryByText('Your history was deleted.')).toBeNull()
}, SLOW)

test('the success message is a status, so it is announced', async () => {
  stubApi()
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Ask about your documents')
  await deleteFromSettings(user, false)

  const message = await screen.findByText('Your history was deleted.')

  expect(message.getAttribute('role')).toBe('status')
}, SLOW)

test('a failed delete leaves the person on Settings in the open dialog, with no message and the chat untouched', async () => {
  const api = stubApi({ failDelete: true })
  window.history.replaceState(null, '', '/app/chats/conv_1')
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Fourteen days.')

  await deleteFromSettings(user, false)

  expect(await within(await screen.findByRole('alertdialog')).findByText("Couldn't delete your data. Try again.")).toBeTruthy()
  expect(window.location.pathname).toBe('/app/settings')
  expect(screen.queryByText('Your history was deleted.')).toBeNull()
  expect(api.count('GET /conversations')).toBe(1)
  expect(screen.getByText('Fourteen days.')).toBeTruthy() // the hidden chat is still mounted
}, SLOW)
