// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { navigate } from '../shell/route'
import { holdDelete } from './holdDelete'
import { Toaster } from './Toaster'

const fetchMock = vi.fn()

beforeEach(() => {
  vi.useFakeTimers()
  fetchMock.mockReset().mockResolvedValue({ ok: true, status: 204 })
  vi.stubGlobal('fetch', fetchMock)
  render(<Toaster />)
})
afterEach(async () => {
  await wait(60_000) // let every held delete settle, so none leaks into the next test
  cleanup()
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
const items = () => screen.queryAllByRole('dialog')
const item = (n: number) => ({ key: `chat:cnv_${n}`, url: `/conversations/cnv_${n}`, title: `Deleted chat ${n}`, failedTitle: `Couldn't delete chat ${n}` })
function hold(n: number, over: Partial<Parameters<typeof holdDelete>[0]> = {}) {
  const hide = vi.fn()
  const unhide = vi.fn()
  act(() => holdDelete({ ...item(n), hide, unhide, ...over }))
  return { hide, unhide }
}
const sent = () => fetchMock.mock.calls.map(([url, init]) => `${init.method} ${url}${init.keepalive ? ' keepalive' : ''}`)

test('hides at once, sends after 10 s, and not before', async () => {
  const { hide, unhide } = hold(1)

  expect(hide).toHaveBeenCalledOnce()
  expect(screen.getByRole('button', { name: 'Undo' })).toBeTruthy()
  await wait(9900)
  expect(fetchMock).not.toHaveBeenCalled()
  await wait(200)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
  expect(unhide).not.toHaveBeenCalled()
})

test('Undo before then cancels the request and shows the item again', async () => {
  const { unhide } = hold(1)

  fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
  await wait(30_000)

  expect(unhide).toHaveBeenCalledOnce()
  expect(fetchMock).not.toHaveBeenCalled()
  expect(items()).toHaveLength(0)
})

test('in-app navigation sends it at once, and the toast stays without Undo', async () => {
  hold(1)

  act(() => navigate('/app/documents'))
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
  expect(items()).toHaveLength(1)
  expect(screen.queryByRole('button', { name: 'Undo' })).toBeNull()
})

test('popstate sends it too', async () => {
  hold(1)

  act(() => void window.dispatchEvent(new PopStateEvent('popstate')))
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
})

test('the move a delete causes (hide or unhide) sends nothing, its own or another held delete', async () => {
  hold(1)
  hold(2, { hide: () => navigate('/'), unhide: () => navigate('/app/chats/cnv_2') })
  expect(screen.getAllByRole('button', { name: 'Undo' })).toHaveLength(2)
  await wait(100)
  expect(fetchMock).not.toHaveBeenCalled()

  fireEvent.click(screen.getAllByRole('button', { name: 'Undo' })[0]) // newest first: chat 2
  await wait(100)

  expect(window.location.pathname).toBe('/app/chats/cnv_2')
  expect(fetchMock).not.toHaveBeenCalled()
  expect(screen.getAllByRole('button', { name: 'Undo' })).toHaveLength(1)
})

test('Dismiss sends it at once', async () => {
  hold(1)

  fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
})

test('Escape on the toast sends it at once', async () => {
  hold(1)
  act(() => screen.getByRole('button', { name: 'Dismiss' }).focus())

  const dismiss = screen.getByRole('button', { name: 'Dismiss' })
  fireEvent.keyDown(dismiss, { key: 'Escape' }) // the first Escape closes the button's tooltip
  expect(sent()).toEqual([])
  fireEvent.keyDown(dismiss, { key: 'Escape' })
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
})

test('the fourth delete pushes the oldest out and sends it; the others keep Undo', async () => {
  for (const n of [1, 2, 3]) hold(n)
  expect(fetchMock).not.toHaveBeenCalled()

  hold(4)
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
  expect(items()).toHaveLength(3)
  expect(screen.getAllByRole('button', { name: 'Undo' })).toHaveLength(3)
})

test('each delete has its own timer, toast and Undo', async () => {
  hold(1)
  await wait(4000)
  hold(2)

  await wait(6100)
  expect(sent()).toEqual(['DELETE /conversations/cnv_1'])
  await wait(4000)
  expect(sent()).toEqual(['DELETE /conversations/cnv_1', 'DELETE /conversations/cnv_2'])
})

test('pagehide sends every held delete with keepalive', async () => {
  hold(1)
  hold(2)

  act(() => void window.dispatchEvent(new Event('pagehide')))
  await wait(0)

  expect(sent()).toEqual(['DELETE /conversations/cnv_1 keepalive', 'DELETE /conversations/cnv_2 keepalive'])
})

test('onDeleted runs after a successful send, and not when it fails', async () => {
  const onDeleted = vi.fn()
  hold(1, { onDeleted })
  await wait(10_100)
  expect(onDeleted).toHaveBeenCalledOnce()

  fetchMock.mockResolvedValue({ ok: false, status: 500 })
  hold(2, { onDeleted })
  await wait(10_100)
  expect(onDeleted).toHaveBeenCalledOnce()
})

test('a 404 counts as done', async () => {
  fetchMock.mockResolvedValue({ ok: false, status: 404 })
  const { unhide } = hold(1)

  await wait(10_100)

  expect(unhide).not.toHaveBeenCalled()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a failed send shows the item again with one Try again toast, also when it fails twice', async () => {
  fetchMock.mockResolvedValue({ ok: false, status: 500 })
  const { hide, unhide } = hold(1)

  await wait(10_100)
  expect(unhide).toHaveBeenCalledOnce()
  expect(screen.getAllByRole('alert')).toHaveLength(1)
  expect(screen.getByRole('alert').textContent).toContain("Couldn't delete chat 1")

  fireEvent.click(screen.getByRole('button', { name: 'Try again', hidden: true }))
  await wait(100)

  expect(hide).toHaveBeenCalledTimes(2)
  expect(sent()).toEqual(['DELETE /conversations/cnv_1', 'DELETE /conversations/cnv_1'])
  expect(unhide).toHaveBeenCalledTimes(2)
  expect(document.querySelectorAll('[role=alertdialog]')).toHaveLength(1) // clicking in the region focuses it, so the hidden alert is gone
})

test('a request that throws is a failure too, and Try again can succeed', async () => {
  fetchMock.mockRejectedValueOnce(new Error('offline'))
  const { unhide } = hold(1)

  await wait(10_100)
  expect(unhide).toHaveBeenCalledOnce()

  fireEvent.click(screen.getByRole('button', { name: 'Try again', hidden: true }))
  await wait(100)

  expect(sent()).toHaveLength(2)
  expect(unhide).toHaveBeenCalledOnce()
})
