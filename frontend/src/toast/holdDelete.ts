import { subscribe } from '../shell/route'
import { toasts } from './useToast'

const HOLD_MS = 10_000

type Held = { send: () => void; leave: () => void }
const held = new Map<string, Held>()
let quiet = 0 // > 0 while a hide or unhide runs: the move it causes must not send anything
let wired = false

/** Runs `fn`, and the in-app navigation it causes does not send the held deletes. `fn` must navigate synchronously. */
function quietly(fn: () => void) {
  quiet++
  try {
    fn()
  } finally {
    quiet--
  }
}

/** Once: send every held delete on in-app navigation (`navigate`, `replace`, `popstate`), and with `keepalive` on `pagehide`. */
function wire() {
  if (wired) return
  wired = true
  subscribe(() => {
    if (!quiet) [...held.values()].forEach((h) => h.send())
  })
  window.addEventListener('pagehide', () => [...held.values()].forEach((h) => h.leave()))
}

/** DELETE `url`; true when it is gone (204, or 404 for already gone). */
async function request(url: string): Promise<boolean> {
  try {
    const response = await fetch(url, { method: 'DELETE' })
    return response.ok || response.status === 404
  } catch {
    return false
  }
}

/**
 * Hide now, send after 10 s; Undo cancels. The request is sent early on in-app navigation and when
 * the toast goes away (closed, swiped, Escape, or pushed out of the stack), and as a `keepalive`
 * request on `pagehide` (`sendBeacon` cannot send a DELETE). A failed send shows the item again with
 * one "Try again" error toast per `key`; a 404 counts as done.
 * `hide` and `unhide` may navigate, but only synchronously: that move does not send the other held deletes.
 */
export function holdDelete(opts: {
  key: string // e.g. "chat:cnv_…"
  url: string // DELETE target, also used for keepalive
  hide: () => void
  unhide: () => void
  title: string // success toast title
  failedTitle: string // error toast title when the send fails
  onDeleted?: () => void // after the request succeeded, so the caller can reload what the delete changed
}): void {
  const { key, url, hide, unhide, title, failedTitle, onDeleted } = opts
  if (held.has(key)) return
  wire()
  let pending = true // false once undone or sent
  let toastId = ''
  const timer = setTimeout(() => send(), HOLD_MS)

  function settle() {
    pending = false
    clearTimeout(timer)
    held.delete(key)
  }
  function send(keepalive = false) {
    if (!pending) return
    settle()
    toasts.update(toastId, { actions: undefined }) // the request has gone: no Undo
    if (keepalive) void fetch(url, { method: 'DELETE', keepalive: true }).catch(() => {})
    else void run()
  }
  async function run() {
    if (await request(url)) return onDeleted?.()
    quietly(unhide)
    toasts.show({
      variant: 'error',
      key: `delete-failed:${key}`,
      title: failedTitle,
      detail: "It's back in the list. Try again.",
      actions: [{ label: 'Try again', onClick: () => { quietly(hide); void run() } }],
    })
  }
  function undo() {
    if (!pending) return
    settle()
    quietly(unhide)
  }

  held.set(key, { send: () => send(), leave: () => send(true) })
  quietly(hide)
  toastId = toasts.show({ variant: 'success', title, hold: true, actions: [{ label: 'Undo', onClick: undo }], onClose: () => send() })
}
