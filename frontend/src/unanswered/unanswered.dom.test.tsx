// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const row = (id: string, question: string, reason: 'not_in_documents' | 'marked_wrong') => ({
  id,
  question,
  count: 1,
  last_asked_at: '2026-11-20T10:00:00Z',
  reason,
  feedback_reason: reason === 'marked_wrong' ? 'wrong' : null,
  dismissal_reason: null,
  dismissed_at: null,
  count_since_dismissed: 0,
  may_be_answered: false,
})

const faults = { list: 0, restore: 0 } // how many of the next list / restore calls fail with a 500

// A stateful stub of the unanswered API; an unknown request throws so a missed endpoint fails the test.
function stubApi(items: ReturnType<typeof row>[], failDismiss = false, recheck: 'resolved' | 'still' | 'error' = 'still') {
  const dismissed: { id: string; body: unknown }[] = []
  const restored: string[] = []
  const resolved: string[] = []
  const rechecked: string[] = []
  const lists = { n: 0 } // GET /unanswered calls, so a refresh can be seen
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = new URL(url, 'http://x').pathname
    if (method === 'GET' && path === '/unanswered') {
      lists.n++
      if (faults.list > 0) return faults.list-- && new Response(null, { status: 500 })
      const wantDismissed = new URL(url, 'http://x').searchParams.get('dismissed') === 'true'
      const isDismissed = (id: string) => dismissed.some((d) => d.id === id) && !restored.includes(id)
      const nDismissed = items.filter((i) => isDismissed(i.id)).length
      items = items.filter((i) => !resolved.includes(i.id))
      return json({
        items: items.filter((i) => isDismissed(i.id) === wantDismissed).map((i) => ({ ...i, dismissal_reason: wantDismissed ? 'fixed' : null })),
        counts: { open: items.length - nDismissed, dismissed: nDismissed },
      })
    }
    if (method === 'POST' && path.endsWith('/recheck')) {
      const id = path.split('/')[2]
      rechecked.push(id)
      if (recheck === 'error') return new Response(null, { status: 503 })
      if (recheck === 'resolved') {
        resolved.push(id)
        return json({ resolved: true, document_title: 'Leave policy' })
      }
      return json({ resolved: false })
    }
    if (method === 'POST' && path.endsWith('/restore')) {
      if (faults.restore > 0) return faults.restore-- && new Response(null, { status: 500 })
      restored.push(path.split('/')[2])
      return new Response(null, { status: 204 })
    }
    if (method === 'POST' && path.endsWith('/dismiss')) {
      if (failDismiss) return new Response(null, { status: 500 })
      const id = path.split('/')[2]
      dismissed.push({ id, body: JSON.parse(String(init?.body)) })
      return new Response(null, { status: 204 })
    }
    if (method === 'GET' && path === '/documents') return json([])
    if (method === 'GET' && path === '/conversations') return json([])
    if (method === 'GET' && path === '/quality') return json({ state: 'not_measured', eval_command: 'x' })
    throw new Error(`unstubbed request: ${method} ${url}`)
  })
  return Object.assign(dismissed, { restored, lists, rechecked })
}

beforeEach(() => {
  window.history.replaceState(null, '', '/app/unanswered')
  sessionStorage.clear()
})
afterEach(() => {
  faults.list = faults.restore = 0
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('a refused question is dismissed in one click and leaves the list', async () => {
  const dismissed = stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByRole('button', { name: 'Dismiss: Refund window?' }))

  expect([...dismissed]).toEqual([{ id: 'uq_1', body: {} }])
  await vi.waitFor(() => expect(screen.queryByText('Refund window?')).toBeNull())
})

test('a Marked wrong question asks for a reason, with focus on the first choice, and stores it', async () => {
  const dismissed = stubApi([row('uq_2', 'Pets allowed?', 'marked_wrong')])
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByRole('button', { name: 'Dismiss: Pets allowed?' }))

  const form = screen.getByRole('form', { name: 'Why dismiss: Pets allowed?' })
  expect(form).toBeTruthy()
  await vi.waitFor(() => expect(document.activeElement).toBe(screen.getByRole('radio', { name: /^Fixed/ })))
  expect((screen.getByRole('radio', { name: /^Fixed/ }) as HTMLInputElement).checked).toBe(true) // Fixed is preselected
  for (const name of [/^Fixed/, /^Not a real problem/, /^Other/]) expect(screen.getByRole('radio', { name })).toBeTruthy()

  await user.click(screen.getByRole('radio', { name: /^Not a real problem/ }))
  await user.type(screen.getByRole('textbox', { name: 'Note (optional)' }), 'duplicate of another')
  await user.click(screen.getByRole('button', { name: 'Dismiss question' }))

  expect([...dismissed]).toEqual([{ id: 'uq_2', body: { reason: 'not_a_problem', note: 'duplicate of another' } }])
  await vi.waitFor(() => expect(screen.queryByText('Pets allowed?')).toBeNull())
})

test('cancelling the reason form returns focus to the Dismiss button', async () => {
  const dismissed = stubApi([row('uq_2', 'Pets allowed?', 'marked_wrong')])
  const user = userEvent.setup()
  render(<App />)
  const dismiss = await screen.findByRole('button', { name: 'Dismiss: Pets allowed?' })

  await user.click(dismiss)
  await user.click(screen.getByRole('button', { name: 'Cancel' }))

  expect(screen.queryByRole('form', { name: 'Why dismiss: Pets allowed?' })).toBeNull()
  await vi.waitFor(() => expect(document.activeElement).toBe(dismiss))
  expect([...dismissed]).toEqual([])
})

test('the sidebar count drops on dismiss and returns on restore, and Restore brings the row back', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents'), row('uq_2', 'Pets allowed?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)
  expect((await screen.findAllByRole('link', { name: 'Unanswered (2)' })).length).toBeGreaterThan(0)

  await user.click(screen.getByRole('button', { name: 'Dismiss: Refund window?' }))
  expect((await screen.findAllByRole('link', { name: 'Unanswered (1)' })).length).toBeGreaterThan(0)

  await user.click(screen.getByRole('button', { name: 'Dismissed 1' }))
  expect(await screen.findByText('Reason: Fixed')).toBeTruthy()
  await user.click(screen.getByRole('button', { name: 'Restore: Refund window?' }))

  expect((await screen.findAllByRole('link', { name: 'Unanswered (2)' })).length).toBeGreaterThan(0)
  await vi.waitFor(() => expect(screen.queryByText('Refund window?')).toBeNull()) // gone from the dismissed list
  await user.click(screen.getByRole('button', { name: 'Open 2' }))
  expect(await screen.findByText('Refund window?')).toBeTruthy()
})

test('a failed list load is inline with Try again, not a toast, and Try again loads it', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  faults.list = 1
  const user = userEvent.setup()
  render(<App />)

  expect(await screen.findByText("Couldn't load unanswered questions.")).toBeTruthy()
  expect(screen.queryByRole('alert')).toBeNull()
  expect(screen.queryByText('Nothing here yet', { exact: false })).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Try again' }))

  expect(await screen.findByText('Refund window?')).toBeTruthy()
  expect(screen.queryByText("Couldn't load unanswered questions.")).toBeNull()
})

test('a failed dismiss shows an error and does not refresh the lists or the sidebar count', async () => {
  const api = stubApi([row('uq_1', 'Refund window?', 'not_in_documents')], true)
  const user = userEvent.setup()
  render(<App />)
  expect((await screen.findAllByRole('link', { name: 'Unanswered (1)' })).length).toBeGreaterThan(0)
  const before = api.lists.n

  await user.click(screen.getByRole('button', { name: 'Dismiss: Refund window?' }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't dismiss 'Refund window?'")
  expect(screen.getByRole('button', { name: 'Try again', hidden: true })).toBeTruthy()
  expect(api.lists.n).toBe(before)
  expect(screen.getByText('Refund window?')).toBeTruthy()
})

test('a failed Undo restore is an error toast with Try again, which restores again; there is no inline message', async () => {
  const api = stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)
  await user.click(await screen.findByRole('button', { name: 'Dismiss: Refund window?' }))
  faults.restore = 1

  await user.click(await screen.findByRole('button', { name: 'Undo' }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't restore 'Refund window?'")
  expect(screen.queryByText(/Couldn't update that question/)).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Try again', hidden: true }))
  await vi.waitFor(() => expect(api.restored).toEqual(['uq_1'])) // the failed call is not recorded by the stub
  expect(await screen.findByText('Refund window?')).toBeTruthy()
})

test('a failed Restore from the Dismissed list is an error toast with Try again', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)
  await user.click(await screen.findByRole('button', { name: 'Dismiss: Refund window?' }))
  await user.click(await screen.findByRole('button', { name: 'Dismissed 1' }))
  await screen.findByText('Reason: Fixed')
  faults.restore = 1

  await user.click(screen.getByRole('button', { name: 'Restore: Refund window?' }))

  expect((await screen.findByRole('alert')).textContent).toContain("Couldn't restore 'Refund window?'")
})

test('Undo after a dismiss restores the question', async () => {
  const api = stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByRole('button', { name: 'Dismiss: Refund window?' }))
  expect(await screen.findByText("Dismissed 'Refund window?'")).toBeTruthy()
  await user.click(await screen.findByRole('button', { name: 'Undo' }))

  expect(api.restored).toEqual(['uq_1'])
  expect(await screen.findByText('Refund window?')).toBeTruthy()
})

test('the Undo toast goes away after ten seconds', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const real = globalThis.setTimeout
  let hide: (() => void) | undefined
  vi.spyOn(globalThis, 'setTimeout').mockImplementation(((fn: () => void, ms?: number, ...args: unknown[]) => {
    if (ms === 10_000) {
      hide = fn
      return 0
    }
    return real(fn, ms, ...args)
  }) as typeof setTimeout)
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByRole('button', { name: 'Dismiss: Refund window?' }))
  expect(await screen.findByRole('button', { name: 'Undo' })).toBeTruthy()
  await act(async () => hide!())

  await vi.waitFor(() => expect(screen.queryByRole('button', { name: 'Undo' })).toBeNull())
})

test('the Open and Dismissed tabs show their counts, which follow a dismiss', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents'), row('uq_2', 'Pets?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)

  expect(await screen.findByRole('button', { name: 'Open 2' })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Dismissed 0' })).toBeTruthy()

  await user.click(screen.getByRole('button', { name: 'Dismiss: Refund window?' }))

  expect(await screen.findByRole('button', { name: 'Open 1' })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Dismissed 1' })).toBeTruthy()
})

test('Re-check on a row now answered removes it and says which document answered', async () => {
  const api = stubApi([row('uq_1', 'Refund window?', 'not_in_documents')], false, 'resolved')
  const user = userEvent.setup()
  render(<App />)

  await user.click(await screen.findByRole('button', { name: 'Re-check: Refund window?' }))

  expect(api.rechecked).toEqual(['uq_1'])
  await vi.waitFor(() => expect(screen.queryByText('Refund window?', { selector: 'p' })).toBeNull())
  expect(screen.getByText("'Refund window?' is now answered")).toBeTruthy()
  expect(screen.getByText("Answered from 'Leave policy'.")).toBeTruthy()
  expect(screen.getByRole('button', { name: 'View' })).toBeTruthy()
})

test('Re-check on a row still not answered keeps it and the mark clears', async () => {
  const marked = { ...row('uq_1', 'Refund window?', 'not_in_documents'), may_be_answered: true }
  const user = userEvent.setup()
  const api = stubApi([marked])
  render(<App />)
  expect(await screen.findByText('May be answered now')).toBeTruthy()
  // after the re-check the backend no longer marks the row
  const fetchWas = globalThis.fetch
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    const res = await fetchWas(url, init)
    if (init?.method === 'POST') marked.may_be_answered = false
    return res
  })

  await user.click(screen.getByRole('button', { name: 'Re-check: Refund window?' }))

  expect(await screen.findByText('Still not answered')).toBeTruthy()
  await vi.waitFor(() => expect(screen.queryByText('May be answered now')).toBeNull())
  expect(screen.getByText('Refund window?')).toBeTruthy()
  expect(api.rechecked).toEqual(['uq_1'])
})

test('a failed Re-check shows an error on its row and keeps the focusable button', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')], false, 'error')
  const user = userEvent.setup()
  render(<App />)
  const button = await screen.findByRole('button', { name: 'Re-check: Refund window?' })

  await user.click(button)

  expect(await screen.findByText('Re-check failed. Try again.')).toBeTruthy()
  expect((button as HTMLButtonElement).disabled).toBe(false)
  expect(screen.getByText('Refund window?')).toBeTruthy()
})

// Wraps the stub with the job endpoints; the test moves `state.job` along and the page's 1 s poll picks it up.
type JobBody = { id: string; kind: string; state: string; done: number; total: number; result: unknown; error: string | null }
function stubJob(job: Partial<JobBody> = {}) {
  const fetchWas = globalThis.fetch
  const state = {
    job: { id: 'job_1', kind: 'recheck_all', state: 'running', done: 1, total: 3, result: null, error: null, ...job } as JobBody,
    posts: [] as unknown[],
    polls: 0,
  }
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (init?.method === 'POST' && url === '/unanswered/recheck-all') {
      state.posts.push(JSON.parse(String(init.body)))
      return json({ job_id: 'job_1' }, 202)
    }
    if (url === '/jobs/job_1') {
      state.polls++
      return json(state.job)
    }
    return fetchWas(url, init)
  })
  return state
}

const three = () => [
  row('uq_1', 'First?', 'not_in_documents'),
  row('uq_2', 'Second?', 'not_in_documents'),
  row('uq_3', 'Third?', 'not_in_documents'),
]

test('Re-check all starts one job, announces its progress and ends with the summary and the failed row', async () => {
  const api = stubApi(three())
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('First?')
  const jobs = stubJob()

  await user.click(screen.getByRole('button', { name: 'Re-check all' }))

  expect(await screen.findByText('Re-checking 1 of 3')).toBeTruthy()
  expect(screen.getByText('Re-checking 1 of 3').closest('[aria-live="polite"]')).toBeTruthy()
  expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(true)
  expect(jobs.posts).toEqual([{ days: 30 }])
  expect(api.rechecked).toEqual([]) // the server re-checks; the page sends no per-row request
  const listsBefore = api.lists.n

  jobs.job = { ...jobs.job, state: 'succeeded', done: 3, result: { resolved: 1, still: 1, failed: ['uq_2'] } }

  expect(await screen.findByText('Re-checked 3 questions', {}, { timeout: 3000 })).toBeTruthy()
  expect(screen.getByText('1 now answered, 1 failed.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'View' })).toBeTruthy()
  expect(screen.queryByText('Re-checking 1 of 3')).toBeNull() // the progress ends with the job
  await vi.waitFor(() => expect(api.lists.n).toBeGreaterThan(listsBefore))
  expect(screen.getAllByText('Re-check failed. Try again.')).toHaveLength(1)
  expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(false)
  expect(sessionStorage.getItem('plumbline.recheckAllJob')).toBeNull()
})

test('a job that succeeds with no result ends the progress and says Re-check all finished.', async () => {
  stubApi(three())
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('First?')
  const jobs = stubJob()
  await user.click(screen.getByRole('button', { name: 'Re-check all' }))
  expect(await screen.findByText('Re-checking 1 of 3')).toBeTruthy()

  jobs.job = { ...jobs.job, state: 'succeeded', done: 3, result: null }

  expect(await screen.findByText('Re-check all finished.', {}, { timeout: 3000 })).toBeTruthy()
  expect(screen.getByRole('button', { name: 'View' })).toBeTruthy()
  expect(screen.queryByText(/Re-checking \d of \d/)).toBeNull()
  expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(false)
})

test('a row Re-check does not hide the progress or the summary of a Re-check all that follows', async () => {
  stubApi(three())
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('First?')
  await user.click(screen.getByRole('button', { name: 'Re-check: First?' }))
  await screen.findByText('Still not answered')
  const jobs = stubJob()

  await user.click(screen.getByRole('button', { name: 'Re-check all' }))

  expect(await screen.findByText('Re-checking 1 of 3')).toBeTruthy()
  jobs.job = { ...jobs.job, state: 'succeeded', done: 3, result: { resolved: 0, still: 3, failed: [] } }
  expect(await screen.findByText('Re-checked 3 questions', {}, { timeout: 3000 })).toBeTruthy()
})

test('a failed job says Re-check all stopped', async () => {
  stubApi(three())
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('First?')
  stubJob({ state: 'failed', error: 'job failed' })

  await user.click(screen.getByRole('button', { name: 'Re-check all' }))

  expect((await screen.findByRole('alert')).textContent).toContain('Re-check all stopped')
  expect(screen.getByRole('button', { name: 'Try again', hidden: true })).toBeTruthy()
  expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(false)
})

test('leaving the page stops polling, and coming back in the same tab resumes the progress', async () => {
  stubApi(three())
  const user = userEvent.setup()
  const first = render(<App />)
  await screen.findByText('First?')
  const jobs = stubJob()
  await user.click(screen.getByRole('button', { name: 'Re-check all' }))
  await screen.findByText('Re-checking 1 of 3')

  first.unmount()
  const polled = jobs.polls
  await new Promise((resolve) => setTimeout(resolve, 1300))
  expect(jobs.polls).toBe(polled)
  expect(sessionStorage.getItem('plumbline.recheckAllJob')).toBe('job_1')

  jobs.job = { ...jobs.job, done: 2 }
  render(<App />)

  expect(await screen.findByText('Re-checking 2 of 3')).toBeTruthy()
})

test('the date range is the app\'s select with the same four options, defaulting to Last 30 days', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const requested: string[] = []
  const inner = fetch
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => {
    requested.push(url)
    return inner(url, init)
  })
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Refund window?')

  const trigger = screen.getByRole('combobox', { name: 'Date range' })
  expect(trigger.textContent).toContain('Last 30 days')
  expect(document.querySelector('select')).toBeNull()
  await user.click(trigger)
  expect((await screen.findAllByRole('option')).map((o) => o.textContent)).toEqual(['Last 7 days', 'Last 30 days', 'Last 90 days', 'All time'])

  await user.click(await screen.findByRole('option', { name: 'Last 7 days' }))
  await vi.waitFor(() => expect(requested.some((u) => u.includes('days=7'))).toBe(true))
  expect(screen.getByRole('combobox', { name: 'Date range' }).textContent).toContain('Last 7 days')

  await user.click(screen.getByRole('combobox', { name: 'Date range' }))
  await user.click(await screen.findByRole('option', { name: 'All time' }))
  await vi.waitFor(() => expect(screen.getByRole('combobox', { name: 'Date range' }).textContent).toContain('All time'))
  expect(requested.filter((u) => u.startsWith('/unanswered')).at(-1)).not.toContain('days=')
})

test('the date range select works by keyboard: Enter opens it, arrows move, Enter picks', async () => {
  stubApi([row('uq_1', 'Refund window?', 'not_in_documents')])
  const user = userEvent.setup()
  render(<App />)
  await screen.findByText('Refund window?')

  screen.getByRole('combobox', { name: 'Date range' }).focus()
  await user.keyboard('{Enter}')
  await screen.findAllByRole('option') // the popup opens after the keypress
  await user.keyboard('{ArrowDown}{ArrowDown}{Enter}')

  await vi.waitFor(() => expect(screen.getByRole('combobox', { name: 'Date range' }).textContent).toContain('All time'))
})
