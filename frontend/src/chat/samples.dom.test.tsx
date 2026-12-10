// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Toaster } from '../toast/Toaster'
import { FirstRun } from './FirstRun'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const setup = (responses: Response[]) => {
  const fetchMock = vi.fn(async () => responses.shift()!)
  vi.stubGlobal('fetch', fetchMock)
  const onIndexed = vi.fn()
  render(
    <>
      <Toaster />
      <FirstRun onIndexed={onIndexed} />
    </>,
  )
  return { fetchMock, onIndexed }
}

test('indexing the samples shows a success toast and continues', async () => {
  const { onIndexed } = setup([new Response(JSON.stringify({ indexed: ['a.md'] }))])

  await userEvent.setup().click(screen.getByRole('button', { name: 'Try the sample documents' }))

  expect(await screen.findByText('Added the sample documents')).toBeTruthy()
  expect(onIndexed).toHaveBeenCalledOnce()
})

test('a failure is an error toast with Try again, which runs it again', async () => {
  const { fetchMock, onIndexed } = setup([new Response(null, { status: 500 }), new Response(JSON.stringify({ indexed: ['a.md'] }))])
  const user = userEvent.setup()

  await user.click(screen.getByRole('button', { name: 'Try the sample documents' }))
  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't add the sample documents")
  expect(onIndexed).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Try again', hidden: true }))

  expect(await screen.findByText('Added the sample documents')).toBeTruthy()
  expect(fetchMock).toHaveBeenCalledTimes(2)
  expect(onIndexed).toHaveBeenCalledOnce()
})
