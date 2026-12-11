// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { AppShell } from './AppShell'
import type { EmbeddingStatus } from './health'

const MISMATCH: EmbeddingStatus = { status: 'mismatch', configured: 'ollama:b', indexed: ['ollama:a'], unrecorded: 0 }
const OK: EmbeddingStatus = { status: 'ok', configured: 'ollama:a', indexed: ['ollama:a'], unrecorded: 0 }
const doc = { document_id: 'doc_1', title: 'a.md', connector: 'markdown', created_at: '2026-01-01', collections: [] }
const documents = { documents: [doc], loaded: true, message: '', refresh: () => {}, remove: async () => {} }
const TOAST = 'Your documents use a different embedding model'

const shell = (embeddingStatus: EmbeddingStatus | null) => (
  <AppShell
    page="chat"
    collapsed={false}
    onToggleCollapse={() => {}}
    chat={{ key: 0, adopted: false }}
    saved={{ status: 'loading' }}
    onConversation={() => {}}
    onNewChat={() => {}}
    unansweredCount={0}
    documents={documents}
    quality={{ quality: null, message: '', retry: () => {} }}
    chatModel="ollama:llama"
    embeddingStatus={embeddingStatus}
  />
)
const marker = () => screen.queryByRole('button', { name: 'Embedding model mismatch: show details' })

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('[]')))
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

test('a mismatch shows a warning toast naming both models, with the fixes, and the sidebar marker, without moving focus into the toast', () => {
  render(shell(MISMATCH))

  expect(screen.getByText(TOAST)).toBeTruthy()
  expect(screen.getByText('ollama:a \u2192 ollama:b')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'How to fix' })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Go to Documents' })).toBeTruthy()
  expect(screen.getByText("Embeddings don't match")).toBeTruthy()
  expect(marker()).toBeTruthy()
  expect(screen.getByRole('region', { name: 'Notifications' }).textContent).toContain(TOAST)
  // the composer takes focus on mount; the toast must not
  expect(screen.getByText(TOAST).closest('[role=dialog]')!.contains(document.activeElement)).toBe(false)
})

test('the toast never hides on its own', () => {
  vi.useFakeTimers()
  render(shell(MISMATCH))

  act(() => vi.advanceTimersByTime(10 * 60 * 1000))

  expect(screen.getByText(TOAST)).toBeTruthy()
})

test('dismissing hides the toast but keeps the marker, and the marker brings the toast back', async () => {
  const user = userEvent.setup()
  render(shell(MISMATCH))

  await user.click(screen.getByRole('button', { name: 'Dismiss' }))
  expect(screen.queryByText(TOAST)).toBeNull()
  expect(marker()).toBeTruthy()

  await user.click(marker()!)
  expect(screen.getByText(TOAST)).toBeTruthy()
})

test('dismissal lasts only until the next page load', async () => {
  const user = userEvent.setup()
  const first = render(shell(MISMATCH))
  await user.click(screen.getByRole('button', { name: 'Dismiss' }))
  first.unmount()

  render(shell(MISMATCH))

  expect(screen.getByText(TOAST)).toBeTruthy()
})

test.each([
  ['ok', OK],
  ['not loaded or failed', null],
] as [string, EmbeddingStatus | null][])('no toast and no marker when the status is %s', (_, status) => {
  render(shell(status))

  expect(screen.queryByText(TOAST)).toBeNull()
  expect(marker()).toBeNull()
})
