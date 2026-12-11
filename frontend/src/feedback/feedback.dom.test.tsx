// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Toaster } from '../toast/Toaster'
import { FeedbackControls } from './FeedbackControls'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const setup = (statuses: number[]) => {
  const fetchMock = vi.fn(async () => new Response(null, { status: statuses.shift() ?? 204 }))
  vi.stubGlobal('fetch', fetchMock)
  render(
    <>
      <Toaster />
      <FeedbackControls answerId="ans_1" />
    </>,
  )
  return fetchMock
}

test('a saved rating shows a success toast', async () => {
  setup([204])

  await userEvent.setup().click(screen.getByRole('button', { name: 'Good answer' }))

  expect(await screen.findByText('Feedback sent')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Good answer' }).getAttribute('aria-pressed')).toBe('true')
})

test('a failed send is an error toast with Try again, which sends the same rating', async () => {
  const fetchMock = setup([500, 204])
  const user = userEvent.setup()

  await user.click(screen.getByRole('button', { name: 'Good answer' }))
  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't send your feedback")
  await user.click(screen.getByRole('button', { name: 'Try again', hidden: true }))

  expect(await screen.findByText('Feedback sent')).toBeTruthy()
  expect(fetchMock).toHaveBeenCalledTimes(2)
})
