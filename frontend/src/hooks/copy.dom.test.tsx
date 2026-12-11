// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Toaster } from '../toast/Toaster'
import { useCopyToClipboard } from './use-copy-to-clipboard'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

function Copy() {
  const { copyToClipboard } = useCopyToClipboard()
  return <button onClick={() => copyToClipboard('synthetic text')}>Copy it</button>
}

test("a failed copy is an error toast: Couldn't copy", async () => {
  const user = userEvent.setup()
  vi.spyOn(navigator.clipboard, 'writeText').mockRejectedValue(new Error('denied'))
  render(
    <>
      <Toaster />
      <Copy />
    </>,
  )

  await user.click(screen.getByRole('button', { name: 'Copy it' }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't copy")
})

test('a successful copy shows a "Copied to clipboard" toast', async () => {
  const user = userEvent.setup() // installs its own clipboard stub
  const writeText = vi.spyOn(navigator.clipboard, 'writeText')
  render(
    <>
      <Toaster />
      <Copy />
    </>,
  )

  await user.click(screen.getByRole('button', { name: 'Copy it' }))

  expect(await screen.findByText('Copied to clipboard')).toBeTruthy()
  expect(writeText).toHaveBeenCalledWith('synthetic text')
})
