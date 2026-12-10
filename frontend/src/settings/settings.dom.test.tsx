// @vitest-environment jsdom
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test } from 'vitest'
import { SettingsPage } from './SettingsPage'

afterEach(cleanup)

const items = (name: string) => within(screen.getByRole('heading', { name }).parentElement!).getAllByRole('listitem').map((li) => li.textContent)

test('has one section, "Your data", under the Settings title', () => {
  render(<SettingsPage />)

  expect(screen.getByRole('heading', { level: 1, name: 'Settings' })).toBeTruthy()
  expect(screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)).toEqual(['Your data'])
  expect(screen.getByRole('region', { name: 'Your data' })).toBeTruthy()
})

test('lists exactly what is deleted', () => {
  render(<SettingsPage />)

  expect(items('Deleted')).toEqual([
    'Chats and their answers, including quoted passages',
    'Feedback on answers',
    'Unanswered questions, open and dismissed',
    'Re-check history',
  ])
})

test('lists exactly what is kept', () => {
  render(<SettingsPage />)

  expect(items('Kept')).toEqual([
    'Documents, their indexed passages and starter questions, unless "Also delete documents" is ticked',
    'Collections (left empty if documents are deleted)',
    'A re-check that is still running',
    'Model and connector settings',
    'Your theme choice (stored in this browser)',
  ])
})

test('offers "Also delete documents", unticked, and it can be ticked and unticked from the keyboard', async () => {
  const user = userEvent.setup()
  render(<SettingsPage />)
  const box = screen.getByRole('checkbox', { name: 'Also delete documents' }) as HTMLInputElement

  expect(box.checked).toBe(false)
  await user.tab() // the header's theme switch comes first
  await user.tab()
  expect(document.activeElement).toBe(box)
  await user.keyboard(' ')
  expect(box.checked).toBe(true)
  await user.keyboard(' ')
  expect(box.checked).toBe(false)
})

test('says the candidates file is the person\'s to delete', () => {
  render(<SettingsPage />)

  const footer = screen.getByText(/If you ran/)
  expect(footer.textContent).toBe(
    "If you ran plumbline-feedback-export, delete evals/feedback/candidates.yaml yourself. Plumbline doesn't manage that file.",
  )
  expect([...footer.querySelectorAll('code')].map((c) => c.textContent)).toEqual(['plumbline-feedback-export', 'evals/feedback/candidates.yaml'])
})

test('has the header theme switch and no second one in the body', () => {
  render(<SettingsPage />)

  expect(screen.getAllByRole('switch')).toHaveLength(1)
  expect(screen.getByRole('banner').contains(screen.getByRole('switch'))).toBe(true)
})
