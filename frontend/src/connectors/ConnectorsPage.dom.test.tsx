// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ConnectorsPage } from './ConnectorsPage'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const connectors = [{ name: 'pdf', extensions: ['.pdf'], contract_version: 1, builtin: true }]
const quality = { state: 'not_measured' as const, eval_command: 'x' }

test('a failed read of the connectors is shown inline, not as a toast, and Try again reads it again', async () => {
  let ok = false
  vi.stubGlobal('fetch', async () => (ok ? new Response(JSON.stringify(connectors)) : new Response('{}', { status: 500 })))
  const user = userEvent.setup()
  render(<ConnectorsPage quality={quality} qualityMessage="" qualityRetry={() => {}} documents={[]} />)

  expect(await screen.findByText("Couldn't load connectors.")).toBeTruthy()
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(screen.queryByRole('alertdialog')).toBeNull()
  expect(screen.queryByText('Build your own')).toBeNull()
  ok = true
  await user.click(screen.getByRole('button', { name: 'Try again' }))

  expect(await screen.findByText('Build your own')).toBeTruthy()
  expect(screen.queryByText("Couldn't load connectors.")).toBeNull()
})

test('a failed read of the quality results is inline too, and Try again asks the caller to read it again', async () => {
  vi.stubGlobal('fetch', async () => new Response(JSON.stringify(connectors)))
  const qualityRetry = vi.fn()
  const user = userEvent.setup()
  render(<ConnectorsPage quality={null} qualityMessage="Couldn't load quality." qualityRetry={qualityRetry} documents={[]} />)

  expect(await screen.findByText("Couldn't load quality.")).toBeTruthy()
  await user.click(screen.getByRole('button', { name: 'Try again' }))

  expect(qualityRetry).toHaveBeenCalledOnce()
})
