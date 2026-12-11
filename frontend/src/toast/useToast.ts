import { Toast } from '@base-ui/react/toast'

export type Variant = 'success' | 'info' | 'warning' | 'error'
export type ToastAction = { label: string; onClick: () => void }
export type ToastInput = {
  variant: Variant
  title: string // past tense, names the thing: "Deleted 'Q3 notes'"
  detail?: string // one line: what it means or what to do; never raw server text
  mono?: string // optional monospace line (e.g. a model id)
  actions?: [ToastAction, ToastAction?]
  hold?: boolean // an undo window: the toast stays 10 s instead of 3
  key?: string // same key updates the existing toast (dedupe, counted failures)
  onClose?: () => void // the toast went away by any route: timer, Dismiss, swipe, Escape, or pushed out by the limit
}
export type ToastData = { mono?: string; actions?: ToastInput['actions'] }

/** The one manager: `Toaster` subscribes to it, so a toast can be shown from anywhere, in or out of React. */
export const manager = Toast.createToastManager<ToastData>()

const AUTO_HIDE_MS = 3000
const UNDO_MS = 10_000

/** Base UI fields for a toast. `timeout: 0` means it stays until dismissed. */
function fields(t: Omit<ToastInput, 'key' | 'onClose'>) {
  const timeout = t.variant === 'warning' || t.variant === 'error' ? 0 : t.hold ? UNDO_MS : AUTO_HIDE_MS
  // An error is `high` priority: Base UI then announces it once through its own hidden alert and hides the toast itself from assistive tech until the region has focus. The others are announced by the region's polite live region.
  return { type: t.variant, priority: t.variant === 'error' ? ('high' as const) : ('low' as const), title: t.title, description: t.detail, timeout, data: { mono: t.mono, actions: t.actions } }
}

export const toasts = {
  /** Shows a toast, or updates the one with the same `key` (and restarts its timer). Returns its id. */
  show: (t: ToastInput): string => manager.add({ id: t.key, ...fields(t), onClose: t.onClose }),
  update: (id: string, t: Partial<ToastInput>): void =>
    manager.update(id, (prev) =>
      fields({
        variant: prev.type as Variant,
        title: prev.title as string,
        detail: prev.description as string | undefined,
        mono: prev.data?.mono,
        actions: prev.data?.actions,
        hold: prev.timeout === UNDO_MS,
        ...t,
      }),
    ),
  dismiss: (id: string): void => manager.close(id),
}

/** The only way to show a toast. */
export function useToast() {
  return toasts
}
