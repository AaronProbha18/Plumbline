// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { SettingsPage } from './SettingsPage'

afterEach(cleanup)

const items = (name: string) => within(screen.getByRole('heading', { name }).parentElement!).getAllByRole('listitem').map((li) => li.textContent)

test('has one section, "Your data", under the Settings title', () => {
  render(<SettingsPage />)

  expect(screen.getByRole('heading', { level: 1, name: 'Settings' })).toBeTruthy()
  expect(screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)).toEqual(['Your data'])
  expect(screen.getByRole('region', { name: 'Your data' })).toBeTruthy()
})

test('the danger card has the board subtitle under its title, and no other intro', () => {
  render(<SettingsPage />)

  const title = screen.getByRole('heading', { level: 3, name: 'Delete everything' })
  expect(title.nextElementSibling?.textContent).toBe("Removes your history from this install. It can't be undone.")
  expect(screen.queryByText(/keeps your chats/)).toBeNull()
})

test('lists exactly what is deleted', () => {
  render(<SettingsPage />)

  expect(items('Deleted')).toEqual([
    'Chats and their answers, including quoted passages',
    'Feedback on answers',
    'Unanswered questions, open and dismissed',
    'Re-check history',
  ])
})

test('lists exactly what is kept', () => {
  render(<SettingsPage />)

  expect(items('Kept')).toEqual([
    'Documents, their indexed passages and starter questions, unless "Also delete documents" is ticked',
    'Collections (left empty if documents are deleted)',
    'A re-check that is still running',
    'Model and connector settings',
    'Your theme choice (stored in this browser)',
  ])
})

test('offers "Also delete documents", unticked, and it can be ticked and unticked from the keyboard', async () => {
  const user = userEvent.setup()
  render(<SettingsPage />)
  const box = screen.getByRole('checkbox', { name: 'Also delete documents' }) as HTMLInputElement

  expect(box.checked).toBe(false)
  await user.tab() // the header's theme switch comes first
  await user.tab()
  expect(document.activeElement).toBe(box)
  await user.keyboard(' ')
  expect(box.checked).toBe(true)
  await user.keyboard(' ')
  expect(box.checked).toBe(false)
})

test('says the candidates file is the person\'s to delete', () => {
  render(<SettingsPage />)

  const footer = screen.getByText(/If you ran/)
  expect(footer.textContent).toBe(
    "If you ran plumbline-feedback-export, delete evals/feedback/candidates.yaml yourself. Plumbline doesn't manage that file.",
  )
  expect([...footer.querySelectorAll('code')].map((c) => c.textContent)).toEqual(['plumbline-feedback-export', 'evals/feedback/candidates.yaml'])
})

test('has the header theme switch and no second one in the body', () => {
  render(<SettingsPage />)

  expect(screen.getAllByRole('switch')).toHaveLength(1)
  expect(screen.getByRole('banner').contains(screen.getByRole('switch'))).toBe(true)
})

// --- the confirm dialog ---------------------------------------------------------------------------

const json = (status: number) => new Response('{}', { status })
const stubFetch = (respond: () => Promise<Response> | Response = () => json(200)) => {
  const fetchMock = vi.fn(async () => respond())
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}
const openDialog = async (user: ReturnType<typeof userEvent.setup>) => {
  await user.click(screen.getByRole('button', { name: 'Delete everything' }))
  return screen.findByRole('alertdialog')
}
const confirmButton = () => within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Delete everything' }) as HTMLButtonElement
const field = () => within(screen.getByRole('alertdialog')).getByRole('textbox') as HTMLInputElement

afterEach(() => vi.unstubAllGlobals())

test('the dialog says there is no undo once, in its description only', async () => {
  stubFetch()
  const user = userEvent.setup()
  render(<SettingsPage />)

  const dialog = await openDialog(user)

  expect(dialog.textContent?.match(/no undo|undone|can't be undone/gi)).toEqual(['no undo'])
  expect(dialog.textContent).toContain('There is no undo.')
})

test('Delete everything opens an alert dialog with focus in the field, and nothing is sent', async () => {
  const fetchMock = stubFetch()
  const user = userEvent.setup()
  render(<SettingsPage />)

  const dialog = await openDialog(user)

  expect(dialog.getAttribute('aria-modal') ?? 'true').toBe('true')
  expect(within(dialog).getByText('Delete everything?')).toBeTruthy()
  await waitFor(() => expect(document.activeElement).toBe(field()))
  expect(field().getAttribute('aria-label') ?? field().labels?.[0]?.textContent).toContain('delete everything')
  expect(fetchMock).not.toHaveBeenCalled()
})

test('the delete button stays disabled until the field equals the phrase exactly', async () => {
  const user = userEvent.setup()
  stubFetch()
  render(<SettingsPage />)
  await openDialog(user)

  expect(confirmButton().disabled).toBe(true)
  for (const wrong of ['delete', 'Delete everything', 'delete everything ', ' delete everything', 'delete  everything']) {
    await user.clear(field())
    await user.type(field(), wrong)
    expect(confirmButton().disabled, JSON.stringify(wrong)).toBe(true)
  }
  await user.clear(field())
  await user.type(field(), 'delete everything')
  expect(confirmButton().disabled).toBe(false)
  await user.type(field(), 'x')
  expect(confirmButton().disabled).toBe(true)
})

test('Escape and Cancel close it without sending anything, and a reopened dialog starts empty', async () => {
  const fetchMock = stubFetch()
  const user = userEvent.setup()
  render(<SettingsPage />)

  await openDialog(user)
  await user.type(field(), 'delete everything')
  await user.keyboard('{Escape}')
  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())

  await openDialog(user)
  expect(field().value).toBe('')
  await user.type(field(), 'delete everything')
  await user.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Cancel' }))
  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())

  expect(fetchMock).not.toHaveBeenCalled()
})

test('typing the phrase and pressing Delete sends the request once, closes, and reports it', async () => {
  const fetchMock = stubFetch()
  const onDeleted = vi.fn()
  const user = userEvent.setup()
  render(<SettingsPage onDeleted={onDeleted} />)
  await openDialog(user)

  await user.type(field(), 'delete everything')
  await user.click(confirmButton())

  await waitFor(() => expect(onDeleted).toHaveBeenCalledWith(false))
  expect(fetchMock).toHaveBeenCalledTimes(1)
  expect(JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)).toEqual({
    confirm: 'delete everything',
    include_documents: false,
  })
  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
})

test('Enter in the field submits only once the phrase matches', async () => {
  const fetchMock = stubFetch()
  const user = userEvent.setup()
  render(<SettingsPage />)
  await openDialog(user)

  await user.type(field(), 'delete{Enter}')
  expect(fetchMock).not.toHaveBeenCalled()
  await user.type(field(), ' everything{Enter}')

  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))
})

test('with "Also delete documents" ticked the description says documents go too, and the request asks for it', async () => {
  const fetchMock = stubFetch()
  const onDeleted = vi.fn()
  const user = userEvent.setup()
  render(<SettingsPage onDeleted={onDeleted} />)

  const without = await openDialog(user)
  expect(without.textContent).not.toContain('documents, their indexed passages')
  await user.keyboard('{Escape}')
  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())

  await user.click(screen.getByRole('checkbox', { name: 'Also delete documents' }))
  const dialog = await openDialog(user)
  expect(dialog.textContent).toContain('Your documents, their indexed passages and starter questions are deleted too.')
  await user.type(field(), 'delete everything')
  await user.click(confirmButton())

  await waitFor(() => expect(onDeleted).toHaveBeenCalledWith(true))
  expect(JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string).include_documents).toBe(true)
})

test('a failed delete keeps the dialog open with a generic message and does not report success', async () => {
  const fetchMock = stubFetch(() => new Response('{"detail":"relation jobs at /srv/db failed"}', { status: 500 }))
  const onDeleted = vi.fn()
  const user = userEvent.setup()
  render(<SettingsPage onDeleted={onDeleted} />)
  await openDialog(user)
  await user.type(field(), 'delete everything')

  await user.click(confirmButton())

  const dialog = screen.getByRole('alertdialog')
  await within(dialog).findByText("Couldn't delete your data. Try again.")
  expect(dialog.textContent).not.toMatch(/relation|srv/)
  expect(onDeleted).not.toHaveBeenCalled()
  expect(confirmButton().disabled).toBe(false) // can retry
  expect(fetchMock).toHaveBeenCalledTimes(1)
})

test('a network failure is the same generic message', async () => {
  stubFetch(() => Promise.reject(new TypeError('network down')))
  const user = userEvent.setup()
  render(<SettingsPage />)
  await openDialog(user)
  await user.type(field(), 'delete everything')

  await user.click(confirmButton())

  expect(await within(screen.getByRole('alertdialog')).findByText("Couldn't delete your data. Try again.")).toBeTruthy()
})

test('while the request runs the buttons are disabled, so a second click sends nothing and Escape does not close it', async () => {
  let finish: (r: Response) => void = () => {}
  const fetchMock = stubFetch(() => new Promise<Response>((resolve) => (finish = resolve)))
  const onDeleted = vi.fn()
  const user = userEvent.setup()
  render(<SettingsPage onDeleted={onDeleted} />)
  await openDialog(user)
  await user.type(field(), 'delete everything')

  await user.click(confirmButton())
  expect(confirmButton().disabled).toBe(true)
  expect((within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Cancel' }) as HTMLButtonElement).disabled).toBe(true)
  await user.click(confirmButton())
  await user.keyboard('{Escape}')
  expect(screen.getByRole('alertdialog')).toBeTruthy()

  finish(json(200))
  await waitFor(() => expect(onDeleted).toHaveBeenCalledTimes(1))
  expect(fetchMock).toHaveBeenCalledTimes(1)
})
