import { Dialog } from '@base-ui/react/dialog'
import { Select } from '@base-ui/react/select'
import { CheckIcon, ChevronDownIcon, RefreshCwIcon, Undo2Icon, UploadIcon, XIcon } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { DisabledReason } from '@/components/ui/tooltip'
import { REASONS } from '../feedback/reasons'
import { PageBody, PageHeader } from '../shell/PageHeader'
import { isPlainClick, navigate } from '../shell/route'
import type { DismissalReason, Job, Range, UnansweredCounts, UnansweredItem } from './api'
import { useRecheckAllJob } from './useRecheckAllJob'
import { useUnanswered } from './useUnanswered'

const DISMISS_REASONS: { value: DismissalReason; label: string; hint: string }[] = [
  { value: 'fixed', label: 'Fixed', hint: 'The answer is right now, for example after a document change.' },
  { value: 'not_a_problem', label: 'Not a real problem', hint: 'The answer was fine, or the feedback was a mistake.' },
  { value: 'other', label: 'Other', hint: 'Say why in the note.' },
]

type DismissBody = { reason?: DismissalReason; note?: string }

/** Where a row's re-check stands: running, still unanswered, or failed. A resolved row leaves the list. */
export type RowState = 'busy' | 'still' | 'error'

const RANGES: { days: Range; label: string }[] = [
  { days: 7, label: 'Last 7 days' },
  { days: 30, label: 'Last 30 days' },
  { days: 90, label: 'Last 90 days' },
  { days: null, label: 'All time' },
]

/** The select's value for a range: `null` (All time) is "no selection" to the select, so it gets a name. */
const rangeKey = (days: Range) => (days === null ? 'all' : String(days))

const CHIP = 'inline-flex items-center rounded-full bg-muted px-2 py-[3px] text-xs font-semibold text-foreground'
const FOCUS = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

/** The reason as text: "Not in your documents", or "Marked wrong: wrong source". */
function reasonText(item: UnansweredItem): string {
  if (item.reason === 'not_in_documents') return 'Not in your documents'
  const label = REASONS.find((r) => r.value === item.feedback_reason)?.label
  return label ? `Marked wrong: ${label.toLowerCase()}` : 'Marked wrong'
}

/** "Reason: Fixed" for a dismissed row, or null when no reason was given. */
function dismissedReason(item: UnansweredItem): string | null {
  const label = DISMISS_REASONS.find((r) => r.value === item.dismissal_reason)?.label
  return label ? `Reason: ${label}` : null
}

/** Dismiss for one row. A Marked wrong row first asks why in a dialog (a reason is required), a refused one dismisses at once. */
function DismissControl({ item, onDismiss }: { item: UnansweredItem; onDismiss: (item: UnansweredItem, body: DismissBody) => void }) {
  const [asking, setAsking] = useState(false)
  const firstReason = useRef<HTMLInputElement>(null)
  const ask = item.reason === 'marked_wrong'

  return (
    <>
      <Button
        type="button"
        variant="outline"
        aria-label={`Dismiss: ${item.question}`}
        aria-haspopup={ask ? 'dialog' : undefined}
        onClick={() => (ask ? setAsking(true) : onDismiss(item, {}))}
        className="min-h-9 px-3 hover:border-destructive/40 hover:bg-destructive/5"
      >
        <XIcon aria-hidden="true" className="size-3.5 shrink-0" />
        Dismiss
      </Button>
      <Dialog.Root open={asking} onOpenChange={setAsking}>
        <Dialog.Portal>
          <Dialog.Backdrop className="fixed inset-0 bg-foreground/40" />
          <Dialog.Popup
            initialFocus={firstReason}
            className="fixed left-1/2 top-1/2 flex max-h-[calc(100vh-2rem)] w-[min(30rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 flex-col gap-4 overflow-y-auto rounded-2xl border border-border bg-background p-6 text-foreground shadow-lg"
          >
            <form
              aria-label={`Why dismiss: ${item.question}`}
              className="flex flex-col gap-4"
              onSubmit={(e) => {
                e.preventDefault()
                const data = new FormData(e.currentTarget)
                const note = String(data.get('note') ?? '').trim()
                setAsking(false)
                onDismiss(item, { reason: data.get('reason') as DismissalReason, ...(note && { note }) })
              }}
            >
              <div>
                <Dialog.Title className="text-lg font-semibold">Why dismiss this?</Dialog.Title>
                <Dialog.Description className="mt-1.5 text-sm leading-normal text-muted-foreground">
                  "{item.question}" was marked wrong. A reason helps tell real quality problems from noise.
                </Dialog.Description>
              </div>
              <fieldset className="flex flex-col gap-2">
                <legend className="sr-only">Reason</legend>
                {DISMISS_REASONS.map((r, i) => (
                  <label
                    key={r.value}
                    className="flex cursor-pointer items-start gap-2.5 rounded-[10px] border border-border px-3 py-2.5 has-checked:border-foreground has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
                  >
                    <input
                      ref={i === 0 ? firstReason : undefined}
                      type="radio"
                      name="reason"
                      value={r.value}
                      defaultChecked={i === 0}
                      required
                      className="mt-0.5 size-4 accent-primary"
                    />
                    <span>
                      <span className="block text-sm font-semibold">{r.label}</span>
                      <span className="block text-small text-muted-foreground">{r.hint}</span>
                    </span>
                  </label>
                ))}
              </fieldset>
              <label className="flex flex-col gap-1.5 text-sm font-semibold">
                <span>
                  Note <span className="font-normal text-muted-foreground">(optional)</span>
                </span>
                <textarea
                  name="note"
                  maxLength={500}
                  rows={3}
                  placeholder="For example: returns policy updated on 28 Nov"
                  className={`resize-y rounded-lg border border-border bg-background px-3 py-2.5 text-sm font-normal placeholder:text-muted-foreground ${FOCUS}`}
                />
              </label>
              <div className="flex justify-end gap-2">
                <Dialog.Close render={<Button type="button" variant="outline" />}>Cancel</Dialog.Close>
                <Button type="submit">Dismiss question</Button>
              </div>
            </form>
          </Dialog.Popup>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  )
}

type ViewProps = {
  items: UnansweredItem[]
  counts: UnansweredCounts
  message: string
  days: Range
  onDays: (days: Range) => void
  onDismiss: (item: UnansweredItem, body: DismissBody) => void
  dismissed: boolean
  onDismissed: (dismissed: boolean) => void
  onRestore: (id: string) => void
  onRecheck: (item: UnansweredItem) => void
  onRecheckAll?: () => void
  /** Re-check all is running or has finished: "Re-checking 2 of 5", then its summary, announced politely. */
  progress?: string
  running?: boolean
  rowState?: Record<string, RowState>
  /** What the last re-check resolved, announced politely. */
  notice?: string
  /** The question just dismissed, offered back with Undo. */
  undo?: { id: string; question: string } | null
}

export function UnansweredView({ items, counts, message, days, onDays, onDismiss, dismissed, onDismissed, onRestore, onRecheck, onRecheckAll, progress = '', running = false, rowState = {}, notice = '', undo }: ViewProps) {
  const total = dismissed ? counts.dismissed : counts.open
  return (
    <div className="flex min-h-full flex-col">
      <PageHeader
        title="Unanswered questions"
        description="Questions Plumbline couldn't answer, and answers people marked wrong. Each one points to a document you may be missing."
      />
      <PageBody className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <nav aria-label="Filter questions" className="inline-flex gap-0.5 rounded-lg bg-muted p-[3px]">
            {[
              { value: false, label: 'Open', count: counts.open },
              { value: true, label: 'Dismissed', count: counts.dismissed },
            ].map((tab) => (
              <button
                key={tab.label}
                type="button"
                aria-pressed={dismissed === tab.value}
                onClick={() => onDismissed(tab.value)}
                className={`inline-flex min-h-9 items-center rounded-md px-3.5 text-sm text-foreground ${FOCUS} ${
                  dismissed === tab.value ? 'bg-background font-semibold shadow-sm' : 'font-medium'
                }`}
              >
                {`${tab.label} ${tab.count}`}
              </button>
            ))}
          </nav>
          {!dismissed && (
            <DisabledReason reason={running ? 'A re-check is already running' : items.length === 0 ? 'No open questions' : undefined}>
              <Button type="button" variant="outline" disabled={running || items.length === 0} onClick={onRecheckAll} className="min-h-9 px-3">
                <RefreshCwIcon aria-hidden="true" className="size-3.5 shrink-0" />
                Re-check all
              </Button>
            </DisabledReason>
          )}
          {/* The label also names the select's hidden form input; the trigger keeps its own aria-label. */}
          <label>
            <span className="sr-only">Date range</span>
            <Select.Root
              value={rangeKey(days)}
              onValueChange={(key) => onDays(RANGES.find((r) => rangeKey(r.days) === key)!.days)}
              items={RANGES.map((r) => ({ value: rangeKey(r.days), label: r.label }))}
            >
              <Select.Trigger
                aria-label="Date range"
                className={`inline-flex min-h-9 items-center gap-2 rounded-lg border border-border bg-background px-3 text-sm font-medium ${FOCUS}`}
              >
                <Select.Value />
                <Select.Icon>
                  <ChevronDownIcon aria-hidden="true" className="size-3.5" />
                </Select.Icon>
              </Select.Trigger>
              <Select.Portal>
                <Select.Positioner align="end" sideOffset={4} alignItemWithTrigger={false}>
                  <Select.Popup className="min-w-40 rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg">
                    <Select.List>
                      {RANGES.map((r) => (
                        <Select.Item
                          key={rangeKey(r.days)}
                          value={rangeKey(r.days)}
                          className="flex cursor-default items-center gap-2 rounded-md px-3 py-1.5 text-sm outline-none focus-visible:bg-accent focus-visible:text-accent-foreground data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground"
                        >
                          <Select.ItemText className="grow">{r.label}</Select.ItemText>
                          <Select.ItemIndicator aria-hidden="true">
                            <CheckIcon className="size-3.5" />
                          </Select.ItemIndicator>
                        </Select.Item>
                      ))}
                    </Select.List>
                  </Select.Popup>
                </Select.Positioner>
              </Select.Portal>
            </Select.Root>
          </label>
        </div>
        {/* A live region must already be in the DOM before its text changes, or screen readers do not announce the change. So these two lines
            stay mounted instead of being rendered only when they have text, and while empty they take no room: empty:-mb-4 cancels the column's gap after them. */}
        <p role="status" aria-live="polite" className="text-sm text-destructive empty:-mb-4">
          {message}
        </p>
        <p role="status" aria-live="polite" className="text-sm text-foreground empty:-mb-4">
          {progress || notice}
        </p>
        {items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {dismissed ? (
              'No dismissed questions.'
            ) : counts.dismissed > 0 ? (
              <>
                No open questions ·{' '}
                <Button type="button" variant="link" className={`h-auto p-0 ${FOCUS}`} onClick={() => onDismissed(true)}>
                  {`${counts.dismissed} dismissed`}
                </Button>
              </>
            ) : (
              "Nothing here yet. Questions Plumbline can't answer, and answers marked wrong, will appear here."
            )}
          </p>
        ) : (
          <ul className="divide-y divide-border rounded-xl border border-border">
            {items.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-x-5 gap-y-3 px-5 py-4">
                <div className="min-w-0 flex-[1_1_20rem]">
                  <p className="text-lead font-semibold">{item.question}</p>
                  <p className="mt-1.5 flex flex-wrap items-center gap-2 text-small text-muted-foreground">
                    {`Asked ${item.count} ${item.count === 1 ? 'time' : 'times'}`} · last{' '}
                    {new Date(item.last_asked_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}
                    {dismissed && item.dismissed_at && ` · dismissed ${new Date(item.dismissed_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}`}
                    {dismissed && item.count_since_dismissed > 0 && ` · ${item.count_since_dismissed} since dismissed`}
                    <span className={CHIP}>{reasonText(item)}</span>
                    {dismissed && dismissedReason(item) && <span className={CHIP}>{dismissedReason(item)}</span>}
                    {!dismissed && item.may_be_answered && <span className={CHIP}>May be answered now</span>}
                    {rowState[item.id] === 'still' && <span role="status">Still not answered</span>}
                    {rowState[item.id] === 'error' && (
                      <span role="status" className="text-destructive">
                        Re-check failed. Try again.
                      </span>
                    )}
                  </p>
                </div>
                {dismissed ? (
                  <Button type="button" variant="outline" aria-label={`Restore: ${item.question}`} onClick={() => onRestore(item.id)} className="min-h-9 px-3 hover:border-success/40 hover:bg-success/5">
                    <Undo2Icon aria-hidden="true" className="size-3.5 shrink-0" />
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
                      className={`inline-flex min-h-9 items-center gap-2 rounded-lg border border-border bg-background px-3 text-sm font-medium hover:bg-muted ${FOCUS}`}
                    >
                      <UploadIcon aria-hidden="true" className="size-3.5 shrink-0" />
                      Add a document
                    </a>
                    <Button
                      type="button"
                      variant="outline"
                      aria-label={`Re-check: ${item.question}`}
                      disabled={running || rowState[item.id] === 'busy'}
                      onClick={() => onRecheck(item)}
                      className="min-h-9 px-3"
                    >
                      <RefreshCwIcon aria-hidden="true" className="size-3.5 shrink-0" />
                      {rowState[item.id] === 'busy' ? 'Re-checking…' : 'Re-check'}
                    </Button>
                    <DismissControl item={item} onDismiss={onDismiss} />
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
        {total > items.length && (
          <p className="text-small text-muted-foreground">{`Showing the ${items.length} most recent of ${total}`}</p>
        )}
        {undo && (
          <div role="status" className="flex items-center gap-3 self-start rounded-[10px] bg-foreground py-2.5 pr-3 pl-4 text-sm text-background">
            Dismissed "{undo.question}"
            <button
              type="button"
              onClick={() => onRestore(undo.id)}
              className={`inline-flex min-h-8 items-center gap-1.5 rounded-md bg-background/15 px-2.5 text-small font-semibold ${FOCUS}`}
            >
              <Undo2Icon aria-hidden="true" className="size-3.5 shrink-0" />
              Undo
            </button>
          </div>
        )}
        <p className="text-small text-muted-foreground">
          {dismissed
            ? 'Dismissed questions stay hidden from the list and the sidebar count. Restoring one brings it back with its full count.'
            : 'Dismissing hides a question but keeps its answers and feedback. If it is asked again, it stays dismissed and its count still goes up.'}
        </p>
      </PageBody>
    </div>
  )
}

/** What the polite live region says about Re-check all: progress, then the summary, or that it stopped. */
function progressText(job: Job | null, lost: boolean): string {
  if (lost || job?.state === 'failed') return 'Re-check all stopped. Try again.'
  if (!job) return ''
  if (job.state === 'succeeded' && job.result)
    return `Re-checked ${job.total} ${job.total === 1 ? 'question' : 'questions'}: ${job.result.resolved} now answered, ${job.result.failed.length} failed`
  return job.total > 0 ? `Re-checking ${job.done} of ${job.total}` : 'Re-checking…'
}

/** Unanswered page: refused and wrong-marked questions for a range, default Last 30 days; `onChanged` fires after a dismiss or restore. */
// ponytail: no loaded flag, so the empty state flashes before the first response; add `loaded` like useDocuments if it matters
export function UnansweredPage({ onChanged }: { onChanged?: () => void }) {
  const [days, setDays] = useState<Range>(30)
  const [dismissed, setDismissed] = useState(false)
  const [undo, setUndo] = useState<{ id: string; question: string } | null>(null)
  const [rowState, setRowState] = useState<Record<string, RowState>>({})
  const [notice, setNotice] = useState('')
  const { items, counts, message, refresh, dismiss, restore, recheck } = useUnanswered(days, dismissed)
  const [hideProgress, setHideProgress] = useState(false)
  /** The job is done: mark the rows whose re-check failed and reload the list (a resolved row leaves it). */
  const finishRecheckAll = (finished: Job) => {
    if (!finished.result) return
    setRowState((s) => ({ ...s, ...Object.fromEntries(finished.result!.failed.map((id) => [id, 'error' as const])) }))
    refresh()
    if (finished.result.resolved > 0) onChanged?.()
  }
  const { job, running, lost, start } = useRecheckAllJob(finishRecheckAll)
  const checkRow = async (item: UnansweredItem) => {
    setNotice('')
    setRowState((s) => ({ ...s, [item.id]: 'busy' }))
    const result = await recheck(item.id)
    setRowState((s) => {
      const next = { ...s, [item.id]: result ? ('still' as const) : ('error' as const) }
      if (result?.resolved) delete next[item.id]
      return next
    })
    if (result?.resolved) {
      setNotice(`Now answered: "${item.question}" (${result.document_title})`)
      onChanged?.()
    }
  }
  const progress = hideProgress ? '' : progressText(job, lost)
  useEffect(() => {
    if (!undo) return
    const timer = setTimeout(() => setUndo(null), 8000)
    return () => clearTimeout(timer)
  }, [undo])
  return (
    <UnansweredView
      items={items}
      counts={counts}
      message={message}
      days={days}
      onDays={setDays}
      onDismiss={async (item, body) => {
        if (await dismiss(item.id, body)) {
          setUndo({ id: item.id, question: item.question })
          onChanged?.()
        }
      }}
      dismissed={dismissed}
      onDismissed={(next) => {
        setUndo(null)
        setDismissed(next)
      }}
      onRestore={async (id) => {
        setUndo(null)
        if (await restore(id)) onChanged?.()
      }}
      onRecheck={(item) => {
        setHideProgress(true)
        checkRow(item)
      }}
      onRecheckAll={() => {
        setHideProgress(false)
        setRowState({})
        start(days)
      }}
      progress={progress}
      running={running}
      rowState={rowState}
      notice={notice}
      undo={undo}
    />
  )
}
