// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } })

beforeEach(() => {
  window.localStorage.clear()
  window.history.replaceState(null, '', '/app/documents')
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string) => {
    const path = new URL(url, 'http://x').pathname
    if (path === '/unanswered') return json({ items: [], counts: { open: 0, dismissed: 0 } })
    if (path === '/quality') return json({ state: 'not_measured', eval_command: 'x' })
    if (['/documents', '/collections', '/conversations'].includes(path)) return json([])
    return new Response(null, { status: 503 }) // status checks, starter questions: not needed here
  })
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.localStorage.clear()
  window.history.replaceState(null, '', '/')
})

// "Collapse persists" (app-shell spec): the choice is stored in localStorage by useCollapsed and read on the next load.
test('Collapse persists: collapsing the sidebar and reloading leaves it collapsed to icons', async () => {
  const user = userEvent.setup()
  const first = render(<App />)
  await user.click(screen.getByRole('button', { name: 'Collapse sidebar' }))
  expect(screen.getByRole('button', { name: 'Expand sidebar' }).getAttribute('aria-expanded')).toBe('false')

  first.unmount() // a reload: the page remounts and only localStorage survives
  render(<App />)

  expect(screen.getByRole('button', { name: 'Expand sidebar' }).getAttribute('aria-expanded')).toBe('false')
  expect(screen.queryByRole('button', { name: 'Collapse sidebar' })).toBeNull()
})
