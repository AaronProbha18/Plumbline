// @vitest-environment jsdom
import { cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ChatPane } from './ChatPane'
import type { StarterQuestion } from './starterQuestions'

beforeEach(() => {
  // jsdom has no ResizeObserver, which the thread viewport needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const q = (question: string, document_title: string): StarterQuestion => ({ question, document_id: 'doc_A', document_title })
const shown = (el: HTMLElement) => [...el.querySelectorAll('.aui-thread-welcome-suggestion')].map((b) => b.textContent)
const OLD_PROMPTS = ['Summarise', 'key dates', 'technical terms', 'sample returns policy', 'What is the returns policy?']

test('a starter question is the title, with its document title as the muted caption', () => {
  const { container } = render(<ChatPane starterQuestions={[q('What is the returns window?', 'Returns')]} />)

  expect(shown(container)).toEqual(['>What is the returns window? Returns'])
  expect(container.querySelector('.aui-thread-welcome-suggestion-text-2')?.className).toContain('text-muted-foreground')
})

test('an empty list shows no suggestions and no fixed prompt', () => {
  const { container } = render(<ChatPane />)

  expect(shown(container)).toEqual([])
  expect(container.querySelector('.aui-thread-welcome-suggestions')?.children).toHaveLength(0)
  for (const text of OLD_PROMPTS) expect(container.textContent).not.toContain(text)
})

test('the thread re-reads suggestions when the list changes after mount', () => {
  const { container, rerender } = render(<ChatPane starterQuestions={[q('First?', 'Doc one')]} />)
  expect(shown(container)).toEqual(['>First? Doc one'])

  rerender(<ChatPane starterQuestions={[q('Second?', 'Doc two')]} />)
  expect(shown(container)).toEqual(['>Second? Doc two'])

  rerender(<ChatPane starterQuestions={[]} />)
  expect(shown(container)).toEqual([])
})
