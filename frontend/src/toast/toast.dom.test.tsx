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
const items = () => screen.queryAllByRole('dialog')
const show = (t: ToastInput) => act(() => void useToast().show(t))
const wait = (ms: number) => act(() => void vi.advanceTimersByTime(ms))

test.each([
  ['success', 'status', 'circle-check'],
  ['info', 'status', 'info'],
  ['warning', 'status', 'triangle-alert'],
  ['error', 'alert', 'circle-alert'],
] as const)('%s toast has role %s and its icon', (variant, role, icon) => {
  const { baseElement } = render(<Toaster />)
  show({ variant, title: 'Saved the notes', detail: 'It is in the list.', mono: 'model:1' })

  const live = screen.getByRole(role)
  expect(live.textContent).toContain('Saved the notes')
  expect(live.textContent).toContain('It is in the list.')
  expect(live.textContent).toContain('model:1')
  expect(live.querySelector(`svg.lucide-${icon}`)).not.toBeNull()
  expect(screen.queryAllByRole(role === 'alert' ? 'status' : 'alert')).toHaveLength(0)
  expect(baseElement.querySelector('[data-type="' + variant + '"]')).not.toBeNull()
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

test('success and info hide after 6 s, and after 10 s with Undo', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  show({ variant: 'info', title: 'Re-check finished', key: 'i' })
  show({ variant: 'success', title: "Deleted 'Notes'", actions: [{ label: 'Undo', onClick: () => {} }] })
  expect(items()).toHaveLength(3)

  wait(5900)
  expect(items()).toHaveLength(3)
  wait(200)
  expect(items().map((i) => i.textContent)).toEqual([expect.stringContaining('Deleted')])
  wait(4000)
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
  wait(4000)

  fireEvent.mouseMove(region())
  wait(60_000)
  expect(items()).toHaveLength(1)

  fireEvent.mouseLeave(region())
  wait(1900)
  expect(items()).toHaveLength(1)
  wait(200)
  expect(items()).toHaveLength(0)
})

test('focus pauses the timer and blurring resumes it', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  wait(4000)

  fireEvent.keyDown(document.body, { key: 'F6' }) // the keyboard route to the region: focus, and the timer pauses
  expect(document.activeElement).toBe(region())
  wait(60_000)
  expect(items()).toHaveLength(1)

  act(() => region().blur())
  wait(1900)
  expect(items()).toHaveLength(1)
  wait(200)
  expect(items()).toHaveLength(0)
})

test('focus inside a toast pauses the timer too', () => {
  render(<Toaster />)
  show({ variant: 'success', title: 'Renamed the chat' })
  wait(4000)

  fireEvent.keyDown(document.body, { key: 'Tab' }) // keyboard modality, so the focus is focus-visible
  act(() => screen.getByRole('button', { name: 'Dismiss' }).focus())
  wait(60_000)
  expect(items()).toHaveLength(1)

  act(() => screen.getByRole('button', { name: 'Dismiss' }).blur())
  wait(2100)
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
  wait(5000)

  show({ variant: 'success', title: 'Copied again', key: 'copy' })

  expect(items()).toHaveLength(1)
  expect(screen.queryByText('Copied')).toBeNull()
  wait(5000)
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

  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  wait(1000)

  expect(onClick).toHaveBeenCalledOnce()
  expect(items()).toHaveLength(0)
})
