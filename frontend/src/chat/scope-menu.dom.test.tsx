// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, expect, test, vi } from 'vitest'
import type { Scope } from './adapter'
import { ScopeChip } from './ScopeChip'
import { ScopeContext } from './scopeContext'
import { ScopeMenu } from './ScopeMenu'

const collections = [
  { id: 'col_hr', name: 'HR Policies', document_count: 2 },
  { id: 'col_it', name: 'IT', document_count: 1 },
]

function Harness({ initial = null }: { initial?: Scope }) {
  const [scope, setScope] = useState<Scope>(initial)
  return (
    <ScopeContext.Provider value={scope}>
      <ScopeMenu collections={collections} totalDocuments={4} scope={scope} onChange={setScope} />
      <ScopeChip />
    </ScopeContext.Provider>
  )
}

afterEach(cleanup)
vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none

test('opens and closes from the keyboard, and announces each choice with its state', async () => {
  const user = userEvent.setup()
  render(<Harness />)
  const trigger = screen.getByRole('button', { name: 'Search scope: All documents' })

  trigger.focus()
  await user.keyboard('{Enter}')
  expect((await screen.findByRole('menuitemradio', { name: /All documents/ })).getAttribute('aria-checked')).toBe('true')
  expect(screen.getByRole('menuitemcheckbox', { name: /HR Policies/ }).getAttribute('aria-checked')).toBe('false')

  await user.keyboard('{Escape}')
  expect(screen.queryByRole('menu')).toBeNull()
  await vi.waitFor(() => expect(document.activeElement).toBe(trigger))
})

test('ticking collections scopes the chat and shows the chip; unticking the last returns to All documents', async () => {
  const user = userEvent.setup()
  render(<Harness />)
  expect(screen.queryByText(/^Searching:/)).toBeNull()

  await user.click(screen.getByRole('button', { name: /Search scope/ }))
  await user.click(await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ }))
  await user.click(screen.getByRole('menuitemcheckbox', { name: /IT/ }))

  expect(screen.getByText('Searching: HR Policies, IT')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Search scope: HR Policies, IT' })).toBeTruthy()

  await user.click(screen.getByRole('menuitemcheckbox', { name: /HR Policies/ }))
  await user.click(screen.getByRole('menuitemcheckbox', { name: /IT/ }))

  expect(screen.queryByText(/^Searching:/)).toBeNull()
  expect(screen.getByRole('button', { name: 'Search scope: All documents' })).toBeTruthy()
})

test('All documents clears the scope', async () => {
  const user = userEvent.setup()
  render(<Harness initial={[{ id: 'col_hr', name: 'HR Policies' }]} />)

  await user.click(screen.getByRole('button', { name: /Search scope/ }))
  await user.click(await screen.findByRole('menuitemradio', { name: /All documents/ }))

  expect(screen.getByRole('button', { name: 'Search scope: All documents' })).toBeTruthy()
})

test('says so when there are no collections', async () => {
  const user = userEvent.setup()
  render(<ScopeMenu collections={[]} totalDocuments={0} scope={null} onChange={() => {}} />)

  await user.click(screen.getByRole('button', { name: /Search scope/ }))

  expect(await screen.findByText('No collections yet')).toBeTruthy()
})

test('All documents shows the total passed in, counting documents in no collection', async () => {
  const user = userEvent.setup()
  render(<Harness />) // 4 documents, 3 of them in collections

  await user.click(screen.getByRole('button', { name: /Search scope/ }))

  expect((await screen.findByRole('menuitemradio', { name: /All documents/ })).textContent).toContain('4')
})

// jsdom evaluates no media queries, so the narrow look is asserted as the `sm:` classes that produce it; a real 360 px browser check is not covered here.
test('below sm the trigger is its icon alone: label and chevron hidden until sm, name kept, same menu', async () => {
  const user = userEvent.setup()
  render(<Harness initial={[{ id: 'col_hr', name: 'HR Policies' }]} />)
  const trigger = screen.getByRole('button', { name: 'Search scope: HR Policies' })

  expect(screen.getAllByText('HR Policies').find((e) => e.closest('button') === trigger)?.className).toMatch(/\bhidden\b.*\bsm:block\b/)
  expect(trigger.querySelector('svg:last-of-type')?.getAttribute('class')).toMatch(/\bhidden\b.*\bsm:block\b/)
  expect(trigger.className).toMatch(/\bw-7\b.*\bsm:w-auto\b/)

  await user.click(trigger)
  expect(await screen.findByRole('menuitemcheckbox', { name: /HR Policies/ })).toBeTruthy()
})

test('the trigger has a tooltip that repeats its name, and follows the scope', () => {
  render(<Harness initial={[{ id: 'col_hr', name: 'HR Policies' }]} />)
  act(() => screen.getByRole('button', { name: 'Search scope: HR Policies' }).focus()) // keyboard focus opens a tooltip at once
  expect(document.querySelector('[data-slot="tooltip-content"]')?.textContent).toBe('Search scope: HR Policies')
})
