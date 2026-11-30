import { UploadIcon } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { REASONS } from '../feedback/reasons'
import { isPlainClick, navigate } from '../shell/route'
import type { DismissalReason, Range, UnansweredItem } from './api'
import { useUnanswered } from './useUnanswered'

const DISMISS_REASONS: { value: DismissalReason; label: string }[] = [
  { value: 'fixed', label: 'Fixed' },
  { value: 'not_a_problem', label: 'Not a real problem' },
  { value: 'other', label: 'Other' },
]

type DismissBody = { reason?: DismissalReason; note?: string }

const RANGES: { days: Range; label: string }[] = [
  { days: 7, label: 'Last 7 days' },
  { days: 30, label: 'Last 30 days' },
  { days: 90, label: 'Last 90 days' },
  { days: null, label: 'All time' },
]

/** The reason as text: "Not in your documents", or "Marked wrong: wrong source". */
function reasonText(item: UnansweredItem): string {
  if (item.reason === 'not_in_documents') return 'Not in your documents'
  const label = REASONS.find((r) => r.value === item.feedback_reason)?.label
  return label ? `Marked wrong: ${label.toLowerCase()}` : 'Marked wrong'
}

/** "Dismissed: fixed", or "Dismissed" when no reason was given. */
function dismissedText(item: UnansweredItem): string {
  const label = DISMISS_REASONS.find((r) => r.value === item.dismissal_reason)?.label
  return label ? `Dismissed: ${label.toLowerCase()}` : 'Dismissed'
}

/** Dismiss for one row. A Marked wrong row first asks why (a reason is required), a refused one dismisses at once. */
function DismissControl({ item, onDismiss }: { item: UnansweredItem; onDismiss: (id: string, body: DismissBody) => void }) {
  const [asking, setAsking] = useState(false)
  const button = useRef<HTMLButtonElement>(null)
  const firstReason = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (asking) firstReason.current?.focus()
  }, [asking])

  return (
    <>
      <Button
        ref={button}
        type="button"
        variant="outline"
        aria-label={`Dismiss: ${item.question}`}
        aria-expanded={item.reason === 'marked_wrong' ? asking : undefined}
        onClick={() => (item.reason === 'marked_wrong' ? setAsking(true) : onDismiss(item.id, {}))}
        className="min-h-9 px-3"
      >
        Dismiss
      </Button>
      {asking && (
        <form
          aria-label={`Why dismiss: ${item.question}`}
          className="flex basis-full flex-col gap-3 rounded-lg border border-border p-3 text-sm"
          onSubmit={(e) => {
            e.preventDefault()
            const data = new FormData(e.currentTarget)
            const note = String(data.get('note') ?? '').trim()
            onDismiss(item.id, { reason: data.get('reason') as DismissalReason, ...(note && { note }) })
          }}
        >
          <fieldset className="flex flex-col gap-1">
            <legend className="mb-1 font-medium text-foreground">Why dismiss this?</legend>
            {DISMISS_REASONS.map((r, i) => (
              <label key={r.value} className="flex items-center gap-2">
                <input
                  ref={i === 0 ? firstReason : undefined}
                  type="radio"
                  name="reason"
                  value={r.value}
                  required
                  className="focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                />
                {r.label}
              </label>
            ))}
          </fieldset>
          <label className="flex flex-col gap-1">
            Note (optional)
            <textarea
              name="note"
              maxLength={500}
              rows={2}
              className="rounded-md border border-border bg-background p-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            />
          </label>
          <div className="flex gap-2">
            <Button type="submit" size="sm">
              Dismiss question
            </Button>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={() => {
                setAsking(false)
                button.current?.focus()
              }}
            >
              Cancel
            </Button>
          </div>
        </form>
      )}
    </>
  )
}

type ViewProps = {
  items: UnansweredItem[]
  message: string
  days: Range
  onDays: (days: Range) => void
  onDismiss: (id: string, body: DismissBody) => void
  dismissed: boolean
  onDismissed: (dismissed: boolean) => void
  onRestore: (id: string) => void
}

export function UnansweredView({ items, message, days, onDays, onDismiss, dismissed, onDismissed, onRestore }: ViewProps) {
  return (
    <div className="flex min-h-full flex-col">
      <header className="flex flex-wrap items-center gap-4 border-b border-border px-4 pt-7 pb-5 md:px-10">
        <div className="min-w-60 grow">
          <h1 className="text-[22px] font-semibold tracking-tight">Unanswered questions</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Questions Plumbline couldn't answer, and answers people marked wrong. Each one points to a document you may be missing.
          </p>
        </div>
        <label>
          <span className="sr-only">Date range</span>
          <select
            value={String(days)}
            onChange={(e) => onDays(e.target.value === 'null' ? null : (Number(e.target.value) as Range))}
            className="min-h-10 rounded-lg border border-border bg-background px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          >
            {RANGES.map((r) => (
              <option key={String(r.days)} value={String(r.days)}>
                {r.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Show</span>
          <select
            value={dismissed ? 'dismissed' : 'open'}
            onChange={(e) => onDismissed(e.target.value === 'dismissed')}
            className="min-h-10 rounded-lg border border-border bg-background px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          >
            <option value="open">Open questions</option>
            <option value="dismissed">Dismissed</option>
          </select>
        </label>
      </header>
      <div className="flex flex-col gap-4 px-4 pt-6 pb-10 md:px-10">
        <p role="status" aria-live="polite" className="min-h-5 text-sm text-destructive">
          {message}
        </p>
        {items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {dismissed
              ? 'No dismissed questions.'
              : "Nothing here yet. Questions Plumbline can't answer, and answers marked wrong, will appear here."}
          </p>
        ) : (
          <ul className="divide-y divide-border rounded-xl border border-border">
            {items.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-x-5 gap-y-3 px-5 py-4">
                <div className="min-w-0 flex-[1_1_20rem]">
                  <p className="text-[15px] font-semibold">{item.question}</p>
                  <p className="mt-1.5 flex flex-wrap items-center gap-2 text-[13px] text-muted-foreground">
                    {`Asked ${item.count} ${item.count === 1 ? 'time' : 'times'}`} · last{' '}
                    {new Date(item.last_asked_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}
                    <span className="inline-flex items-center rounded-full bg-muted px-2 py-[3px] text-xs font-semibold text-foreground">
                      {dismissed ? dismissedText(item) : reasonText(item)}
                    </span>
                  </p>
                </div>
                {dismissed ? (
                  <Button type="button" variant="outline" aria-label={`Restore: ${item.question}`} onClick={() => onRestore(item.id)} className="min-h-9 px-3">
                    Restore
                  </Button>
                ) : (
                  <>
                    <a
                      href="/app/documents"
                      aria-label={`Add a document for: ${item.question}`}
                      onClick={(e) => {
                        if (isPlainClick(e)) {
                          e.preventDefault()
                          navigate('/app/documents')
                        }
                      }}
                      className="inline-flex min-h-9 items-center gap-2 rounded-lg border border-border bg-background px-3 text-sm font-medium hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                    >
                      <UploadIcon aria-hidden="true" className="size-3.5 shrink-0" />
                      Add a document
                    </a>
                    <DismissControl item={item} onDismiss={onDismiss} />
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className="text-[13px] text-muted-foreground">
          Questions are grouped when they match after ignoring case and spacing. Nothing here leaves your machine.
        </p>
      </div>
    </div>
  )
}

/** Unanswered page: refused and wrong-marked questions for a range, default Last 30 days; `onChanged` fires after a dismiss or restore. */
// ponytail: no loaded flag, so the empty state flashes before the first response; add `loaded` like useDocuments if it matters
export function UnansweredPage({ onChanged }: { onChanged?: () => void }) {
  const [days, setDays] = useState<Range>(30)
  const [dismissed, setDismissed] = useState(false)
  const { items, message, dismiss, restore } = useUnanswered(days, dismissed)
  return (
    <UnansweredView
      items={items}
      message={message}
      days={days}
      onDays={setDays}
      onDismiss={async (...args) => {
        await dismiss(...args)
        onChanged?.()
      }}
      dismissed={dismissed}
      onDismissed={setDismissed}
      onRestore={async (id) => {
        await restore(id)
        onChanged?.()
      }}
    />
  )
}
