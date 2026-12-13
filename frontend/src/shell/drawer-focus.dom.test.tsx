// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { SidebarDrawer } from './SidebarDrawer'

afterEach(cleanup)

test('Drawer takes focus on open and returns it to the menu button on close', async () => {
  const user = userEvent.setup()
  render(<SidebarDrawer page="chat" documentCount={0} unansweredCount={0} onNewChat={() => {}} />)
  const menu = screen.getByRole('button', { name: 'Open menu' })

  await user.click(menu)
  const dialog = await screen.findByRole('dialog')
  await vi.waitFor(() => expect(dialog.contains(document.activeElement)).toBe(true))

  await user.keyboard('{Escape}')
  await vi.waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  await vi.waitFor(() => expect(document.activeElement).toBe(menu))
})
