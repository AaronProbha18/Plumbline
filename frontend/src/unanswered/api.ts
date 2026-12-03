export type UnansweredItem = {
  id: string
  question: string
  count: number
  last_asked_at: string
  reason: 'not_in_documents' | 'marked_wrong'
  feedback_reason: string | null
  /** Set only on dismissed items. */
  dismissal_reason: DismissalReason | null
  /** ISO 8601; null on open items. */
  dismissed_at: string | null
  /** In-range asks after `dismissed_at`; 0 on open items. */
  count_since_dismissed: number
  /** A document was added after the last event and the last re-check. */
  may_be_answered: boolean
}

/** The number of groups in each tab for the requested range. */
export type UnansweredCounts = { open: number; dismissed: number }

export type UnansweredResponse = { items: UnansweredItem[]; counts: UnansweredCounts }

export type DismissalReason = 'fixed' | 'not_a_problem' | 'other'

/** The day ranges the backend accepts; null is all time. */
export type Range = 7 | 30 | 90 | null

/** GET /unanswered; `dismissed` lists the dismissed groups instead. Throws on any failure; the caller shows a generic message. */
export async function listUnanswered(days: Range, dismissed = false): Promise<UnansweredResponse> {
  const params = new URLSearchParams()
  if (days !== null) params.set('days', String(days))
  if (dismissed) params.set('dismissed', 'true')
  const query = params.toString()
  const response = await fetch(query ? `/unanswered?${query}` : '/unanswered')
  if (!response.ok) throw new Error(`list unanswered failed (${response.status})`)
  return response.json()
}

const path = (id: string, action: 'dismiss' | 'restore' | 'recheck') => `/unanswered/${encodeURIComponent(id)}/${action}`

/** POST /unanswered/{id}/dismiss. A Marked wrong group needs a `reason`. Throws on anything but 204. */
export async function dismissUnanswered(id: string, body: { reason?: DismissalReason; note?: string } = {}): Promise<void> {
  const response = await fetch(path(id, 'dismiss'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (response.status !== 204) throw new Error(`dismiss unanswered failed (${response.status})`)
}

/** POST /unanswered/{id}/restore. Throws on anything but 204. */
export async function restoreUnanswered(id: string): Promise<void> {
  const response = await fetch(path(id, 'restore'), { method: 'POST' })
  if (response.status !== 204) throw new Error(`restore unanswered failed (${response.status})`)
}

/** The outcome of a re-check: resolved with the first cited document's title, or still unanswered. */
export type RecheckResult = { resolved: boolean; document_title?: string }

/** POST /unanswered/{id}/recheck. Throws on anything but 200 (404 unknown or dismissed, 503 model failure). */
export async function recheckUnanswered(id: string): Promise<RecheckResult> {
  const response = await fetch(path(id, 'recheck'), { method: 'POST' })
  if (!response.ok) throw new Error(`recheck unanswered failed (${response.status})`)
  return response.json()
}

/** What a finished Re-check all job returns: counts, and the public ids of rows whose re-check failed. */
export type RecheckAllResult = { resolved: number; still: number; failed: string[] }

/** A background job as GET /jobs/{id} returns it. */
export type Job = {
  id: string
  kind: string
  state: 'queued' | 'running' | 'succeeded' | 'failed'
  done: number
  total: number
  /** Set once the job succeeded. */
  result: RecheckAllResult | null
  /** Fixed text when the job failed. */
  error: string | null
}

/** POST /unanswered/recheck-all. Resolves to the job id: a new job (202) or the one already running (200). Throws on anything else. */
export async function startRecheckAll(days: Range): Promise<string> {
  const response = await fetch('/unanswered/recheck-all', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ days }),
  })
  if (response.status !== 200 && response.status !== 202) throw new Error(`recheck all failed (${response.status})`)
  return (await response.json()).job_id
}

/** A failed request that carries its HTTP status, so a caller can tell 404 from the rest. */
export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

/** GET /jobs/{id}. Throws an ApiError on anything but 200 (404 for an unknown id). */
export async function getJob(id: string): Promise<Job> {
  const response = await fetch(`/jobs/${encodeURIComponent(id)}`)
  if (!response.ok) throw new ApiError(`get job failed (${response.status})`, response.status)
  return response.json()
}
