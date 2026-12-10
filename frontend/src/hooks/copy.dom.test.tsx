// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Toaster } from '../toast/Toaster'
import { useCopyToClipboard } from './use-copy-to-clipboard'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function Copy() {
  const { copyToClipboard } = useCopyToClipboard()
  return <button onClick={() => copyToClipboard('synthetic text')}>Copy it</button>
}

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
