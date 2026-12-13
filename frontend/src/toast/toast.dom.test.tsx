// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { Toaster } from './Toaster'
import { useToast, type ToastInput } from './useToast'

beforeEach(() => {
  vi.useFakeTimers()
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const region = () => screen.getByRole('region', { name: 'Notifications' })
// An error is an alertdialog, hidden from assistive tech until the region has focus (its hidden alert announces it), so look it up by DOM, not role.
const items = () => [...document.querySelectorAll<HTMLElement>('[role=dialog],[role=alertdialog]')]
const button = (name: string) => screen.getByRole('button', { name, hidden: true })
const show = (t: ToastInput) => act(() => void useToast().show(t))
const wait = (ms: number) => act(() => void vi.advanceTimersByTime(ms))

test.each([
  ['success', 'circle-check'],
  ['info', 'info'],
  ['warning', 'triangle-alert'],
  ['error', 'circle-alert'],
] as const)('%s toast shows its text and icon in the polite Notifications region', (variant, icon) => {
  const { baseElement } = render(<Toaster />)
  show({ variant, title: 'Saved the notes', detail: 'It is in the list.', mono: 'model:1' })

  const item = items()[0]
  expect(region().getAttribute('aria-live')).toBe('polite')
  expect(region().contains(item)).toBe(true)
  expect(item.textContent).toContain('Saved the notes')
  expect(item.textContent).toContain('It is in the list.')
  expect(item.textContent).toContain('model:1')
  expect(item.querySelector(`svg.lucide-${icon}`)).not.toBeNull()
  expect(baseElement.querySelector('[data-type="' + variant + '"]')).not.toBeNull()
})

test('an error is also an alert with its title and detail, and the others are not', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Fine' })
  expect(screen.queryAllByRole('alert')).toHaveLength(0)

  show({ variant: 'error', title: "Couldn't save", detail: 'Try again.', key: 'e' })

  expect(screen.getByRole('alert').textContent).toContain("Couldn't save")
  expect(screen.getByRole('alert').textContent).toContain('Try again.')
})

test('a toast is a region, does not take focus, F6 reaches the region, and Dismiss is a named button', () => {
  render(
    <>
      <input aria-label="Name" />
      <Toaster />
    </>,
  )
  const input = screen.getByLabelText('Name')
  input.focus()

  show({ variant: 'success', title: 'Renamed the chat' })
  expect(document.activeElement).toBe(input)

  fireEvent.keyDown(input, { key: 'F6' })
  expect(document.activeElement).toBe(region())

  fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
  wait(1000)
  expect(items()).toHaveLength(0)
})

test('success and info hide after 3 s, and after 10 s when held', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  show({ variant: 'info', title: 'Re-check finished', key: 'i' })
  show({ variant: 'success', title: "Deleted 'Notes'", hold: true })
  expect(items()).toHaveLength(3)

  wait(2900)
  expect(items()).toHaveLength(3)
  wait(200)
  expect(items().map((i) => i.textContent)).toEqual([expect.stringContaining('Deleted')])
  wait(7000)
  expect(items()).toHaveLength(0)
})

test('warning and error stay until dismissed', () => {
  render(<Toaster />)
  show({ variant: 'warning', title: 'The embedding model changed' })
  show({ variant: 'error', title: "The chat wasn't deleted" })

  wait(10 * 60_000)

  expect(items()).toHaveLength(2)
})

test('hover pauses the timer and leaving resumes it', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  wait(2000)

  fireEvent.mouseMove(region())
  wait(60_000)
  expect(items()).toHaveLength(1)

  fireEvent.mouseLeave(region())
  wait(900)
  expect(items()).toHaveLength(1)
  wait(200)
  expect(items()).toHaveLength(0)
})

test('focus pauses the timer and blurring resumes it', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  wait(2000)

  fireEvent.keyDown(document.body, { key: 'F6' }) // the keyboard route to the region: focus, and the timer pauses
  expect(document.activeElement).toBe(region())
  wait(60_000)
  expect(items()).toHaveLength(1)

  act(() => region().blur())
  wait(900)
  expect(items()).toHaveLength(1)
  wait(200)
  expect(items()).toHaveLength(0)
})

test('focus inside a toast pauses the timer too', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  wait(2000)

  fireEvent.keyDown(document.body, { key: 'Tab' }) // keyboard modality, so the focus is focus-visible
  act(() => screen.getByRole('button', { name: 'Dismiss' }).focus())
  wait(60_000)
  expect(items()).toHaveLength(1)

  act(() => screen.getByRole('button', { name: 'Dismiss' }).blur())
  wait(1100)
  expect(items()).toHaveLength(0)
})

test('at most 3 are visible', () => {
  render(<Toaster />)
  for (const n of [1, 2, 3, 4]) show({ variant: 'warning', title: `Problem ${n}` })

  expect(items()).toHaveLength(3)
  expect(screen.queryByText('Problem 1')).toBeNull()
  expect(screen.getByText('Problem 4')).toBeTruthy()
})

test('the same key updates the toast and restarts its timer', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Copied', key: 'copy' })
  wait(2000)

  show({ variant: 'success', title: 'Copied again', key: 'copy' })

  expect(items()).toHaveLength(1)
  expect(screen.queryByText('Copied')).toBeNull()
  wait(2000)
  expect(items()).toHaveLength(1)
})

test('failures of one kind become one counted toast', () => {
  render(<Toaster />)
  const toast = useToast()
  let id = ''
  for (const n of [1, 2, 3]) act(() => void (id = toast.show({ variant: 'error', key: 'upload-failed', title: n === 1 ? "1 file wasn't added" : `${n} files weren't added` })))

  expect(id).toBe('upload-failed')
  expect(items()).toHaveLength(1)
  expect(screen.getByRole('alert').textContent).toContain("3 files weren't added")
})

test('update changes a shown toast and dismiss removes it', () => {
  render(<Toaster />)
  let id = ''
  act(() => void (id = useToast().show({ variant: 'success', title: 'Uploading', detail: 'One moment.' })))

  act(() => useToast().update(id, { variant: 'error', title: "Couldn't upload" }))

  expect(screen.getByRole('alert').textContent).toContain("Couldn't upload")
  expect(screen.getByRole('alert').textContent).toContain('One moment.')
  act(() => useToast().dismiss(id))
  wait(1000)
  expect(items()).toHaveLength(0)
})

test('actions run, then close the toast', () => {
  render(<Toaster />)
  const onClick = vi.fn()
  show({ variant: 'error', title: "Couldn't delete", actions: [{ label: 'Try again', onClick }, { label: 'View', onClick: () => {} }] })

  fireEvent.click(button('Try again'))
  wait(1000)

  expect(onClick).toHaveBeenCalledOnce()
  expect(items()).toHaveLength(0)
})

/** The text of `el` without anything aria-hidden (an error toast hides itself and is announced by its hidden alert). */
function visibleText(el: HTMLElement) {
  const copy = el.cloneNode(true) as HTMLElement
  copy.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove())
  return copy.textContent ?? ''
}

/** Elements that announce `text`: a live region (aria-live not off, or role alert/status) outside any aria-hidden subtree. */
function announcers(text: string) {
  return [...document.body.querySelectorAll<HTMLElement>('*')].filter((el) => {
    if (!visibleText(el).includes(text) || el.closest('[aria-hidden="true"]')) return false
    const live = el.getAttribute('aria-live')
    const role = el.getAttribute('role')
    return (live !== null && live !== 'off') || role === 'alert' || role === 'status'
  })
}

test.each(['error', 'warning', 'info', 'success'] as const)('a %s toast is announced once, not by two nested live regions', (variant) => {
  render(<Toaster />)
  show({ variant, title: 'Announced exactly once' })

  // The Viewport's polite region wraps every toast, so any second live source inside it (a role on
  // the toast) is a duplicate; an error's alert must then be the only one, outside the polite region.
  const sources = announcers('Announced exactly once')
  const outermost = sources.filter((el) => !sources.some((o) => o !== el && o.contains(el)))
  expect(sources.length).toBe(outermost.length)
  expect(sources.length).toBe(1)
})

test('the 10 s window comes from `hold`, not from the action label', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Held', hold: true, actions: [{ label: 'Bring it back', onClick: () => {} }] })
  show({ variant: 'success', title: 'Labelled only', actions: [{ label: 'Undo', onClick: () => {} }] })

  wait(6100)

  expect(items().map((i) => i.textContent)).toEqual([expect.stringContaining('Held')])
  wait(4000)
  expect(items()).toHaveLength(0)
})

test('a toast that hides by itself has a countdown line as long as its time, and the others have none', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat', key: 'a' })
  show({ variant: 'success', title: "Deleted 'Notes'", hold: true, key: 'b' })
  show({ variant: 'error', title: "The chat wasn't deleted", key: 'c' })

  const bars = [...document.querySelectorAll<HTMLElement>('[data-testid=toast-progress]')]
  expect(bars.map((b) => b.style.animationDuration).sort()).toEqual(['10000ms', '3000ms'])
})

test('a toast updated in place gets a new countdown line', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Copied', key: 'copy' })
  const first = document.querySelector('[data-testid=toast-progress]')

  show({ variant: 'success', title: 'Copied again', key: 'copy' })

  expect(document.querySelector('[data-testid=toast-progress]')).not.toBe(first)
})

test('the countdown line pauses while the window is out of focus, as the timer does', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  const bar = () => document.querySelector<HTMLElement>('[data-testid=toast-progress]')!

  act(() => void window.dispatchEvent(new FocusEvent('focus', { relatedTarget: document.body })))
  expect(bar().style.animationPlayState).toBe('')
  act(() => void window.dispatchEvent(new Event('blur')))
  expect(bar().style.animationPlayState).toBe('paused')
  act(() => void window.dispatchEvent(new FocusEvent('focus', { relatedTarget: document.body })))
  expect(bar().style.animationPlayState).toBe('')
})
