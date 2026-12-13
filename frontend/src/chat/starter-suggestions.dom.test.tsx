// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Scope } from './adapter'
import { ChatPane } from './ChatPane'
import { ScopedChat } from './ScopedChat'

const A: Scope = [{ id: 'col_A', name: 'A' }]
const B: Scope = [{ id: 'col_B', name: 'B' }]
const OLD_PROMPTS = ['Summarise', 'key dates', 'technical terms', 'sample returns policy', 'What is the returns policy?']

let fetchMock: ReturnType<typeof vi.fn>

// Synthetic questions per scope id ('' is All documents).
const bank: Record<string, object[]> = {
  '': [{ question: 'All docs question?', document_id: 'doc_1', document_title: 'Returns' }],
  col_A: [{ question: 'A question?', document_id: 'doc_2', document_title: 'Warranty' }],
  col_B: [{ question: 'B question?', document_id: 'doc_3', document_title: 'Shipping' }],
}

beforeEach(() => {
  // jsdom has no ResizeObserver, which the thread viewport needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  fetchMock = vi.fn(async (url: string) => {
    if (!url.startsWith('/starter-questions')) return new Response('event: done\ndata: {}\n\n')
    const id = new URL(url, 'http://x').searchParams.get('scope') ?? ''
    return new Response(JSON.stringify({ questions: bank[id] ?? [] }))
  })
  vi.stubGlobal('fetch', fetchMock)
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const shown = (el: HTMLElement) => [...el.querySelectorAll('.aui-thread-welcome-suggestion')].map((b) => b.textContent)
const questionCalls = () => fetchMock.mock.calls.filter((c: any) => c[0].startsWith('/starter-questions')).length

test('a starter question is the title, with its document title as the muted caption', async () => {
  const { container } = render(<ChatPane hasDocuments />)

  await vi.waitFor(() => expect(shown(container)).toEqual(['All docs question?Returns']))
  expect(container.querySelector('.aui-thread-welcome-suggestion-text-2')?.className).toContain('text-muted-foreground')
  // The design board: a labelled group, the document on its own line (its full title is a tooltip only when cut off, never a native title), and a name that says where it came from.
  expect(screen.getByRole('heading', { name: 'Questions from your documents' })).toBeTruthy()
  expect(container.querySelector('.aui-thread-welcome-suggestion-text-2')?.hasAttribute('title')).toBe(false)
  expect(screen.getByRole('button', { name: 'Ask: All docs question? (from Returns)' })).toBeTruthy()
  for (const text of OLD_PROMPTS) expect(container.textContent).not.toContain(text)
})

test('a collection scope shows only that collection\'s questions', async () => {
  const detail = { conversation_id: 'conv_A', title: 't', scope: A, turns: [] }
  const { container } = render(<ScopedChat title="t" documentCount={2} saved={detail} onConversation={() => {}} />)

  await vi.waitFor(() => expect(shown(container)).toEqual(['A question?Warranty']))
})

test('a collection scope names the collection in the group heading, and no heading shows without questions', async () => {
  const { rerender } = render(<ChatPane hasDocuments scope={A} />)
  expect(await screen.findByRole('heading', { name: 'Questions from A' })).toBeTruthy()

  rerender(<ChatPane hasDocuments scope={[{ id: 'col_none', name: 'None' }]} />)
  await vi.waitFor(() => expect(screen.queryByRole('heading', { name: /Questions from/ })).toBeNull())
})

test('switching scope on an empty chat replaces the questions, and switching back restores them', async () => {
  const { container, rerender } = render(<ChatPane hasDocuments scope={null} />)
  await vi.waitFor(() => expect(shown(container)).toEqual(['All docs question?Returns']))

  rerender(<ChatPane hasDocuments scope={B} />)
  await vi.waitFor(() => expect(shown(container)).toEqual(['B question?Shipping']))

  rerender(<ChatPane hasDocuments scope={null} />)
  await vi.waitFor(() => expect(shown(container)).toEqual(['All docs question?Returns']))
})

test('a click sends the question with the scope it was shown for', async () => {
  const user = userEvent.setup()
  render(<ChatPane hasDocuments scope={A} />)

  await user.click(await screen.findByRole('button', { name: /A question\?/ }))

  await vi.waitFor(() => expect(fetchMock.mock.calls.some((c: any) => c[0] === '/chat')).toBe(true))
  const body = JSON.parse(fetchMock.mock.calls.find((c: any) => c[0] === '/chat')![1].body)
  expect(body.scope).toEqual(['col_A'])
  expect(body.messages.at(-1)).toEqual({ role: 'user', content: 'A question?' })
})

test('a suggestion is reached by Tab and sent with Enter, with the scope it was shown for', async () => {
  const user = userEvent.setup()
  render(<ChatPane hasDocuments scope={A} />)
  const suggestion = await screen.findByRole('button', { name: /A question\?/ })

  for (let i = 0; i < 10 && document.activeElement !== suggestion; i++) await user.tab()
  expect(document.activeElement).toBe(suggestion)
  await user.keyboard('{Enter}')

  await vi.waitFor(() => expect(fetchMock.mock.calls.some((c: any) => c[0] === '/chat')).toBe(true))
  const body = JSON.parse(fetchMock.mock.calls.find((c: any) => c[0] === '/chat')![1].body)
  expect(body.scope).toEqual(['col_A'])
  expect(body.messages.at(-1)).toEqual({ role: 'user', content: 'A question?' })
})

test('no questions once the chat has a message, including after a scope change', async () => {
  const user = userEvent.setup()
  const { container, rerender } = render(<ChatPane hasDocuments scope={A} />)
  await user.click(await screen.findByRole('button', { name: /A question\?/ }))
  await vi.waitFor(() => expect(fetchMock.mock.calls.some((c: any) => c[0] === '/chat')).toBe(true))
  await vi.waitFor(() => expect(shown(container)).toEqual([]))
  const before = questionCalls()

  rerender(<ChatPane hasDocuments scope={B} />)

  expect(shown(container)).toEqual([])
  expect(questionCalls()).toBe(before)
})

test('a failed request shows no questions and no error', async () => {
  fetchMock.mockImplementation(async () => new Response('boom', { status: 500 }))
  const { container } = render(<ChatPane hasDocuments />)

  await vi.waitFor(() => expect(questionCalls()).toBe(1))
  expect(shown(container)).toEqual([])
  expect(screen.queryByRole('alert')).toBeNull()
})
