// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TextMessagePartProvider } from '@assistant-ui/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { MarkdownText } from '@/components/assistant-ui/elements/markdown-text'
import type { Citation } from './adapter'
import { Citations } from './Citations'
import { CitationContext, citationView } from './citationView'

const citations: Citation[] = [
  { id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: 'Within 14 days.', indexed: true },
  { id: 'c2', document_id: 'doc_2', title: 'Handbook', locator: 'p. 2', text: null, indexed: true },
]
const answer = 'Refunds take 14 days [c1]. Leave is set by the handbook [c2].'
const scrollIntoView = vi.fn()

beforeEach(() => {
  Element.prototype.scrollIntoView = scrollIntoView // jsdom has none
})
afterEach(() => {
  cleanup()
  scrollIntoView.mockReset()
})

function Answer() {
  const view = citationView(answer, citations, 'm1')
  return (
    <CitationContext.Provider value={view}>
      <TextMessagePartProvider text={answer} isRunning={false}>
        <MarkdownText />
      </TextMessagePartProvider>
      <Citations citations={citations} view={view} />
    </CitationContext.Provider>
  )
}

test('activating a chip opens its card and scrolls it into view', async () => {
  render(<Answer />)
  const card = screen.getByRole('button', { name: /Returns Policy/ })
  expect(card.getAttribute('aria-expanded')).toBe('false')

  await userEvent.click(await screen.findByRole('link', { name: 'Source 1' }))

  expect(card.getAttribute('aria-expanded')).toBe('true')
  expect(screen.getByText('Within 14 days.')).toBeTruthy()
  expect(scrollIntoView).toHaveBeenCalledTimes(1)
  expect(scrollIntoView.mock.contexts[0]).toBe(card)
  await vi.waitFor(() => expect(document.activeElement).toBe(card))
})

test('a second activation keeps the card open', async () => {
  render(<Answer />)
  const chip = await screen.findByRole('link', { name: 'Source 1' })

  await userEvent.click(chip)
  await userEvent.click(chip)

  expect(screen.getByRole('button', { name: /Returns Policy/ }).getAttribute('aria-expanded')).toBe('true')
})

test('a chip for a card without a passage scrolls to it and has nothing to open', async () => {
  render(<Answer />)

  await userEvent.click(await screen.findByRole('link', { name: 'Source 2' }))

  expect(scrollIntoView).toHaveBeenCalledTimes(1)
  expect(screen.queryByText('Within 14 days.')).toBeNull()
})

test('keyboard only: Tab reaches the chips then the cards, Enter on a chip opens its card, Space toggles it', async () => {
  const user = userEvent.setup()
  render(<Answer />)
  await screen.findByRole('link', { name: 'Source 1' })

  await user.tab()
  expect(document.activeElement).toBe(screen.getByRole('link', { name: 'Source 1' }))
  await user.tab()
  expect(document.activeElement).toBe(screen.getByRole('link', { name: 'Source 2' }))
  await user.tab()
  const card = screen.getByRole('button', { name: /Returns Policy/ })
  expect(document.activeElement).toBe(card) // Source 2's card is not a stop: nothing to expand

  await user.tab({ shift: true })
  await user.tab({ shift: true })
  await user.keyboard('{Enter}') // on chip 1
  expect(card.getAttribute('aria-expanded')).toBe('true')
  await vi.waitFor(() => expect(document.activeElement).toBe(card))
  await user.keyboard(' ')
  expect(card.getAttribute('aria-expanded')).toBe('false')
})
