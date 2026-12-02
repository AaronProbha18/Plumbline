// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { ConversationDetail } from '@/conversations/api'
import type { Scope } from './adapter'
import { ChatPane } from './ChatPane'
import { ScopedChat } from './ScopedChat'

const saved = (scope: ConversationDetail['scope']): ConversationDetail => ({
  conversation_id: 'conv_A',
  title: 'HR chat',
  scope,
  turns: [],
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const chatCalls = (m: ReturnType<typeof vi.fn>) => m.mock.calls.filter((c: any) => c[0] === '/chat') as any[]

async function ask(detail?: ConversationDetail) {
  // jsdom has no ResizeObserver, which the thread viewport needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  const fetchMock = vi.fn(async () => new Response('event: done\ndata: {}\n\n'))
  vi.stubGlobal('fetch', fetchMock)
  const user = userEvent.setup()
  render(<ScopedChat title="t" documentCount={2} samples={false} saved={detail} onConversation={() => {}} />)
  await user.type(await screen.findByLabelText('Ask a question about your documents'), 'Leave policy?')
  await user.click(screen.getByRole('button', { name: 'Send message' }))
  await vi.waitFor(() => expect(chatCalls(fetchMock)).toHaveLength(1))
  return JSON.parse(chatCalls(fetchMock)[0][1].body)
}

test('a reopened chat sends the scope it was saved with', async () => {
  const body = await ask(saved([{ id: 'col_hr', name: 'HR Policies' }]))

  expect(body.scope).toEqual(['col_hr'])
})

test('a chat saved with All documents, or a new chat, sends no scope', async () => {
  expect(await ask(saved(null))).not.toHaveProperty('scope')
  cleanup()
  expect(await ask()).not.toHaveProperty('scope')
})

test('a new scope is sent from the next question on', async () => {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  const fetchMock = vi.fn(async () => new Response('event: done\ndata: {}\n\n'))
  vi.stubGlobal('fetch', fetchMock)
  const user = userEvent.setup()
  const pane = (scope: Scope) => <ChatPane scope={scope} />
  const { rerender } = render(pane(null))
  const ask = async (q: string) => {
    await user.type(await screen.findByLabelText('Ask a question about your documents'), q)
    await user.click(screen.getByRole('button', { name: 'Send message' }))
  }

  await ask('one?')
  await vi.waitFor(() => expect(chatCalls(fetchMock)).toHaveLength(1))
  rerender(pane([{ id: 'col_hr', name: 'HR' }]))
  await ask('two?')
  await vi.waitFor(() => expect(chatCalls(fetchMock)).toHaveLength(2))

  const scopes = chatCalls(fetchMock).map((c) => JSON.parse(c[1].body).scope)
  expect(scopes).toEqual([undefined, ['col_hr']])
})
