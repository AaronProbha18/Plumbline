// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test } from 'vitest'
import type { Citation } from './adapter'
import { Citations } from './Citations'
import { citationView } from './citationView'

afterEach(cleanup)

const citations: Citation[] = [
  { id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: 'Within 14 days.', indexed: true },
  { id: 'c2', document_id: 'doc_2', title: 'Handbook', locator: 'p. 2', text: null, indexed: true },
]
const view = citationView('A [c1] B [c2].', citations, 'm1')

test('a card toggles its passage and keeps aria-expanded correct', async () => {
  render(<Citations citations={citations} view={view} />)
  const card = screen.getByRole('button', { name: /Returns Policy/ })

  expect(card.getAttribute('aria-expanded')).toBe('false')
  expect(screen.queryByText('Within 14 days.')).toBeNull()

  await userEvent.click(card)
  expect(card.getAttribute('aria-expanded')).toBe('true')
  expect(screen.getByText('Within 14 days.')).toBeTruthy()

  await userEvent.click(card)
  expect(card.getAttribute('aria-expanded')).toBe('false')
  expect(screen.queryByText('Within 14 days.')).toBeNull()
})

test('a card without a passage is not a button and does not expand', () => {
  render(<Citations citations={citations} view={view} />)

  expect(screen.queryByRole('button', { name: /Handbook/ })).toBeNull()
  expect(screen.getByText('Handbook')).toBeTruthy()
})

test('a card is reached and toggled by keyboard', async () => {
  const user = userEvent.setup()
  render(<Citations citations={citations} view={view} />)

  await user.tab()
  const card = screen.getByRole('button', { name: /Returns Policy/ })
  expect(document.activeElement).toBe(card)
  await user.keyboard('{Enter}')
  expect(card.getAttribute('aria-expanded')).toBe('true')
  await user.keyboard(' ')
  expect(card.getAttribute('aria-expanded')).toBe('false')
})
