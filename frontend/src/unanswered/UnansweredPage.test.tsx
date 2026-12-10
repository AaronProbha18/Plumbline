import type { ReactElement, ReactNode } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { UnansweredItem } from './api'
import { UnansweredView } from './UnansweredPage'

afterEach(() => vi.unstubAllGlobals())

const item = (over: Partial<UnansweredItem> = {}): UnansweredItem => ({
  id: 'uq_1',
  dismissal_reason: null,
  question: 'What is the refund window?',
  count: 3,
  last_asked_at: '2026-11-20T10:00:00Z',
  reason: 'not_in_documents',
  feedback_reason: null,
  dismissed_at: null,
  count_since_dismissed: 0,
  may_be_answered: false,
  ...over,
})
const counts = { open: 2, dismissed: 1 }
const noop = { onDismiss: () => {}, onDismissed: () => {}, onRestore: () => {}, onRecheck: () => {} }
const view = (items: UnansweredItem[], extra: { message?: string; days?: 7 | 30 | 90 | null; dismissed?: boolean } = {}) =>
  renderToStaticMarkup(<UnansweredView items={items} counts={counts} message={extra.message ?? ''} days={extra.days ?? 30} onDays={() => {}} {...noop} dismissed={extra.dismissed ?? false} />)

function find(node: ReactNode, match: (el: ReactElement<Record<string, any>>) => boolean): ReactElement<Record<string, any>> | null {
  if (!node || typeof node !== 'object') return null
  if (Array.isArray(node)) {
    for (const child of node) {
      const found = find(child, match)
      if (found) return found
    }
    return null
  }
  const el = node as ReactElement<Record<string, any>>
  if (match(el)) return el
  return find(el.props?.children, match)
}

describe('UnansweredView', () => {
  it('says how many exist when the tab has more groups than are listed', () => {
    const many = Array.from({ length: 100 }, (_, i) => item({ id: `uq_${i}`, question: `Q${i}?` }))
    const html = renderToStaticMarkup(
      <UnansweredView items={many} counts={{ open: 250, dismissed: 0 }} message="" days={30} onDays={() => {}} {...noop} dismissed={false} />,
    )
    expect(html).toContain('Showing the 100 most recent of 250')
  })

  it('says nothing about a limit when every group is listed', () => {
    expect(view([item(), item({ id: 'uq_2' })])).not.toContain('Showing the')
  })

  it('shows the question, count, date and reason of a row', () => {
    const html = view([item(), item({ question: 'Pets?', count: 1 })])
    expect(html).toContain('What is the refund window?')
    expect(html).toContain('Asked 3 times')
    expect(html).toContain('Asked 1 time ')
    expect(html).toContain(new Date('2026-11-20T10:00:00Z').toLocaleDateString(undefined, { dateStyle: 'medium' }))
    expect(html).toContain('Not in your documents')
  })

  it('words a wrong-marked reason as text', () => {
    const wrong = item({ reason: 'marked_wrong', feedback_reason: 'wrong_source' })
    expect(view([wrong])).toContain('Marked wrong: wrong source')
    expect(view([{ ...wrong, feedback_reason: null }])).toContain('Marked wrong<')
  })

  it('links every row to the Documents page', () => {
    const html = view([item(), item({ question: 'Pets?' })])
    expect(html.match(/href="\/app\/documents"/g)).toHaveLength(2)
    expect(html).toContain('aria-label="Add a document for: Pets?"')
  })

  it('handles a plain click as navigation and leaves modified clicks alone', () => {
    const pushState = vi.fn()
    vi.stubGlobal('window', { history: { pushState }, location: { pathname: '/' }, addEventListener() {}, removeEventListener() {} })
    const tree = UnansweredView({ items: [item()], counts, message: '', days: 30, onDays: () => {}, ...noop, dismissed: false })
    const link = find(tree, (el) => el.type === 'a')!
    const event = { button: 0, metaKey: false, ctrlKey: false, shiftKey: false, altKey: false, preventDefault: vi.fn() }
    link.props.onClick({ ...event, ctrlKey: true })
    expect(pushState).not.toHaveBeenCalled()
    link.props.onClick(event)
    expect(event.preventDefault).toHaveBeenCalled()
    expect(pushState).toHaveBeenCalledWith(null, '', '/app/documents')
  })

  it('uses the app\'s select for the date range, not a native one, showing the current range', () => {
    const html = view([], { days: 30 })

    expect(html).not.toMatch(/<select\b|<option\b/)
    expect(html).toMatch(/<button[^>]*role="combobox"[^>]*aria-label="Date range"[^>]*>.*Last 30 days/)
    expect(renderToStaticMarkup(<UnansweredView items={[]} counts={counts} message="" days={null} onDays={() => {}} {...noop} dismissed={false} />)).toContain('All time')
  })

  it('takes no room above the list for the empty status lines', () => {
    const html = view([item()])
    const statuses = html.match(/<p role="status"[^>]*>/g) ?? []

    expect(statuses).toHaveLength(2)
    for (const s of statuses) {
      expect(s).toContain('empty:-mb-4') // an empty line cancels the column gap after it
      expect(s).not.toContain('min-h-5') // no reserved height
    }
  })

  it('gives every row a Dismiss button named with its question', () => {
    const html = view([item(), item({ id: 'uq_2', question: 'Pets?', reason: 'marked_wrong' })])
    expect(html).toContain('aria-label="Dismiss: What is the refund window?"')
    expect(html).toContain('aria-label="Dismiss: Pets?"')
  })

  it('lists dismissed rows with their reason and a Restore button, without Dismiss', () => {
    const html = view([item({ dismissal_reason: 'not_a_problem' }), item({ id: 'uq_2', question: 'Pets?' })], { dismissed: true })
    expect(html).toContain('Reason: Not a real problem')
    expect(html).toContain('Dismissed 1<')
    expect(html).toContain('aria-label="Restore: What is the refund window?"')
    expect(html).not.toContain('aria-label="Dismiss:')
    expect(html).not.toContain('Add a document')
    expect(html).toMatch(/aria-pressed="true"[^>]*>Dismissed/)
  })

  it('shows each tab with its count, whichever tab is selected', () => {
    for (const dismissed of [false, true]) {
      const html = view([], { dismissed })
      expect(html).toMatch(/>Open 2</)
      expect(html).toMatch(/>Dismissed 1</)
    }
  })

  it('shows the dismissal date and the asks since on a dismissed row', () => {
    const when = new Date('2026-11-22T10:00:00Z')
    const html = view([item({ dismissed_at: when.toISOString(), count_since_dismissed: 2 })], { dismissed: true })
    expect(html).toContain(`dismissed ${when.toLocaleDateString(undefined, { dateStyle: 'medium' })}`)
    expect(html).toContain('2 since dismissed')
  })

  it('shows no "since dismissed" text when it was not asked again', () => {
    const html = view([item({ dismissed_at: '2026-11-22T10:00:00Z', count_since_dismissed: 0 })], { dismissed: true })
    expect(html).toContain('dismissed ')
    expect(html).not.toContain('since dismissed')
  })

  it('has its own empty state for dismissed', () => {
    expect(view([], { dismissed: true })).toContain('No dismissed questions.')
  })

  it('maps the Open and Dismissed buttons and calls Restore with the id', () => {
    const onDismissed = vi.fn()
    const onRestore = vi.fn()
    const tree = UnansweredView({ items: [item()], counts, message: '', days: 30, onDays: () => {}, ...noop, onDismissed, onRestore, dismissed: true })
    find(tree, (el) => el.type === 'button' && el.props.children === 'Open 2')!.props.onClick()
    expect(onDismissed).toHaveBeenLastCalledWith(false)
    find(tree, (el) => el.type === 'button' && el.props.children === 'Dismissed 1')!.props.onClick()
    expect(onDismissed).toHaveBeenLastCalledWith(true)
    find(tree, (el) => el.props['aria-label'] === 'Restore: What is the refund window?')!.props.onClick()
    expect(onRestore).toHaveBeenCalledWith('uq_1')
  })

  it('shows the empty state only when there are no rows and nothing was dismissed', () => {
    const none = { open: 0, dismissed: 0 }
    const empty = (c = none) => renderToStaticMarkup(<UnansweredView items={[]} counts={c} message="" days={30} onDays={() => {}} {...noop} dismissed={false} />)
    expect(empty()).toContain('Nothing here yet')
    expect(view([item()])).not.toContain('Nothing here yet')
    expect(empty({ open: 0, dismissed: 3 })).not.toContain('Nothing here yet')
  })

  it('after the last question is dismissed, says so and links to the Dismissed tab', () => {
    const onDismissed = vi.fn()
    const tree = UnansweredView({ items: [], counts: { open: 0, dismissed: 3 }, message: '', days: 30, onDays: () => {}, ...noop, onDismissed, dismissed: false })
    expect(renderToStaticMarkup(tree)).toContain('No open questions · ')
    expect(find(tree, (el) => el.type === 'button' && el.props.children === 'Dismissed 3')).not.toBeNull() // the tab reads the same count
    const link = find(tree, (el) => el.props.children === '3 dismissed')!
    link.props.onClick()
    expect(onDismissed).toHaveBeenLastCalledWith(true)
  })

  it('shows a failure in a status region', () => {
    expect(view([], { message: "Couldn't load unanswered questions. Try again." })).toMatch(/role="status"[^>]*>Couldn(&#x27;|')t load/)
  })
})

describe('UnansweredView re-check', () => {
  it('shows May be answered now only on marked open rows', () => {
    const html = view([item({ may_be_answered: true }), item({ id: 'uq_2', question: 'Pets?' })])
    expect(html.match(/May be answered now/g)).toHaveLength(1)
  })

  it('gives each row a named Re-check button', () => {
    expect(view([item()])).toContain('aria-label="Re-check: What is the refund window?"')
  })

  it('disables the button while a row is re-checking', () => {
    const html = renderToStaticMarkup(
      <UnansweredView items={[item()]} counts={counts} message="" days={30} onDays={() => {}} {...noop} dismissed={false} rowState={{ uq_1: 'busy' }} />,
    )
    expect(html).toMatch(/<button[^>]*aria-label="Re-check: What is the refund window\?"[^>]*disabled/)
  })

  it('keeps "Still not answered" neutral, and a failed re-check in the danger colour', () => {
    const html = (state: 'still' | 'error') =>
      renderToStaticMarkup(
        <UnansweredView items={[item()]} counts={counts} message="" days={30} onDays={() => {}} {...noop} dismissed={false} rowState={{ uq_1: state }} />,
      )

    expect(html('still')).toMatch(/<span role="status">Still not answered<\/span>/)
    expect(html('still')).not.toContain('text-success') // success is for a now-answered result, which leaves the list
    expect(html('error')).toMatch(/<span role="status" class="text-destructive">Re-check failed\. Try again\.<\/span>/)
  })

  it('has no Re-check on the dismissed tab', () => {
    expect(view([item({ dismissed_at: '2026-11-22T10:00:00Z' })], { dismissed: true })).not.toContain('Re-check')
  })
})

describe('UnansweredView re-check all', () => {
  it('offers Re-check all on the open tab only', () => {
    expect(view([item()])).toContain('Re-check all')
    expect(view([item({ dismissed_at: '2026-11-22T10:00:00Z' })], { dismissed: true })).not.toContain('Re-check all')
  })

  it('disables Re-check all with nothing listed, and the row buttons while it runs', () => {
    expect(view([])).toMatch(/<button[^>]*disabled[^>]*>(?:(?!<\/button>).)*Re-check all/)
    const html = renderToStaticMarkup(
      <UnansweredView items={[item()]} counts={counts} message="" days={30} onDays={() => {}} {...noop} dismissed={false} running progress="Re-checking 1 of 1" />,
    )
    expect(html).toMatch(/<button[^>]*aria-label="Re-check: What is the refund window\?"[^>]*disabled/)
    expect(html).toContain('Re-checking 1 of 1')
  })
})
