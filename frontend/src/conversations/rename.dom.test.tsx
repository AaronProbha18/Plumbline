// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '@/App'

vi.setConfig({ testTimeout: 15_000 }) // renders the whole App

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const chat = { conversation_id: 'cnv_1', title: 'Alpha notes', updated_at: '2026-01-02T00:00:00Z' }
let patchStatus = 200
const requests: string[] = []

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  requests.length = 0
  patchStatus = 200
})

async function rename(to: string) {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${new URL(url, 'http://x').pathname}`
    requests.push(key)
    if (key === 'GET /documents') return json([{ document_id: 'doc_1', title: 'Sample Policy', connector: 'upload', created_at: '2026-01-01T00:00:00Z', collections: [] }])
    if (key === 'GET /conversations') return json([chat])
    if (key === 'GET /unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (key === 'GET /quality') return json({ state: 'not_measured', eval_command: 'x' })
    if (key === 'PATCH /conversations/cnv_1') return patchStatus === 200 ? json({ ...chat, title: to }) : json({}, patchStatus)
    throw new Error(`unstubbed request: ${key}`)
  })
  const user = userEvent.setup()
  render(<App />)
  await user.click((await screen.findAllByRole('button', { name: 'Rename Alpha notes' }))[0])
  const input = screen.getAllByLabelText('Chat title')[0]
  await user.clear(input)
  await user.type(input, to)
  await user.click(screen.getAllByRole('button', { name: 'Save title' })[0])
  return user
}

test('renaming a chat shows a success toast', async () => {
  await rename('Beta notes')

  expect(await screen.findByText("Renamed the chat to 'Beta notes'")).toBeTruthy()
})

test('a failed rename is an error toast with Try again, which sends it again', async () => {
  patchStatus = 500
  const user = await rename('Beta notes')

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't rename the chat")
  patchStatus = 200
  await user.click(screen.getByRole('button', { name: 'Try again', hidden: true }))

  expect(await screen.findByText("Renamed the chat to 'Beta notes'")).toBeTruthy()
  expect(requests.filter((r) => r.startsWith('PATCH'))).toHaveLength(2)
})
