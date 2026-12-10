// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Toaster } from '../toast/Toaster'
import { ConnectorsPage } from './ConnectorsPage'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('a failed read of the connectors is an error toast, and the page shows no cards', async () => {
  vi.stubGlobal('fetch', async () => new Response('{}', { status: 500 }))
  render(
    <>
      <Toaster />
      <ConnectorsPage quality={null} qualityMessage="" documents={[]} />
    </>,
  )

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't load connectors")
  expect(screen.queryByText('Build your own')).toBeNull()
})

test('a failed read of the quality results is an error toast too', async () => {
  vi.stubGlobal('fetch', async () => new Response('[]'))
  render(
    <>
      <Toaster />
      <ConnectorsPage quality={null} qualityMessage="Couldn't load quality. Try again." documents={[]} />
    </>,
  )

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't load quality")
})
