// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { SidebarDrawer } from './SidebarDrawer'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('Drawer takes focus on open and returns it to the menu button on close', async () => {
  // jsdom has no ResizeObserver; stubbed in case the drawer content needs it.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('fetch', async (url: string) => {
    throw new Error(`unstubbed request: ${url}`)
  })
  const user = userEvent.setup()
  render(<SidebarDrawer page="chat" documentCount={0} unansweredCount={0} onNewChat={() => {}} />)
  const menu = screen.getByRole('button', { name: 'Open menu' })

  await user.click(menu)
  const dialog = await screen.findByRole('dialog')
  expect(dialog.contains(document.activeElement)).toBe(true)

  await user.keyboard('{Escape}')
  await vi.waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(document.activeElement).toBe(menu)
})
