import { Toast } from '@base-ui/react/toast'
import { useEffect, useState } from 'react'
import { CircleAlertIcon, CircleCheckIcon, InfoIcon, TriangleAlertIcon, XIcon, type LucideIcon } from 'lucide-react'
import { WithTooltip } from '@/components/ui/tooltip'
import { manager, type ToastData, type Variant } from './useToast'

const VARIANTS: Record<Variant, { icon: LucideIcon; chip: string }> = {
  success: { icon: CircleCheckIcon, chip: 'text-success' },
  info: { icon: InfoIcon, chip: 'text-card-foreground' },
  warning: { icon: TriangleAlertIcon, chip: 'bg-warning-muted text-warning' },
  error: { icon: CircleAlertIcon, chip: 'bg-destructive-muted text-destructive' },
}
const BUTTON =
  'inline-flex min-h-8 items-center gap-1.5 rounded-lg px-2.5 text-small font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring'

/** The thin line that fills as the toast's time runs out; the toast slides out when it is full. It pauses with the timer (hover, focus, or the window out of focus). */
function Progress({ ms, restart }: { ms: number; restart?: number }) {
  const [away, setAway] = useState(() => !document.hasFocus())
  useEffect(() => {
    const on = () => setAway(false)
    const off = () => setAway(true)
    window.addEventListener('focus', on)
    window.addEventListener('blur', off)
    return () => {
      window.removeEventListener('focus', on)
      window.removeEventListener('blur', off)
    }
  }, [])
  return (
    <span aria-hidden="true" className="pointer-events-none absolute inset-x-0 bottom-0 h-[3px] motion-reduce:hidden">
      <span
        key={restart} // a toast updated in place starts its line again, as its timer starts again
        data-testid="toast-progress"
        className="toast-progress block h-full origin-left bg-primary/60 group-data-[expanded]:[animation-play-state:paused]"
        style={{ animationDuration: `${ms}ms`, animationPlayState: away ? 'paused' : undefined }}
      />
    </span>
  )
}

function Item({ toast }: { toast: Toast.Root.ToastObject<ToastData> }) {
  const variant = (toast.type ?? 'info') as Variant
  const { icon: Icon, chip } = VARIANTS[variant]
  const { mono, actions } = toast.data ?? {}
  return (
    <Toast.Root
      toast={toast}
      className={`group relative flex overflow-hidden rounded-[14px] border bg-card py-3.5 pr-3.5 pl-4 shadow-lg outline-none transition duration-200 ease-out focus-visible:ring-3 focus-visible:ring-ring data-[starting-style]:translate-y-2 data-[starting-style]:opacity-0 data-[ending-style]:translate-x-4 data-[ending-style]:opacity-0 motion-reduce:transition-none ${variant === 'warning' ? 'border-warning-border' : 'border-border'}`}
    >
      <Toast.Content className="flex min-w-0 grow gap-3">
        <span className={`flex size-8 shrink-0 items-center justify-center rounded-full ${chip}`}>
          <Icon aria-hidden="true" className="size-4" />
        </span>
        <div className="flex min-w-0 grow flex-col gap-1.5 text-card-foreground">
          <Toast.Title render={<p />} className="text-sm leading-[1.4] font-semibold" />
          <Toast.Description render={<p />} className="text-small leading-normal text-muted-foreground empty:hidden" />
          {mono && <code className="max-w-full self-start rounded-md bg-muted px-1.5 py-px font-mono text-xs break-all text-foreground">{mono}</code>}
          {actions && (
            <div className="flex flex-wrap gap-2 pt-1">
              {actions.map(
                (a, i) =>
                  a && (
                    <button
                      key={a.label}
                      type="button"
                      onClick={() => {
                        a.onClick() // first: a held delete's Undo must run before the close below
                        manager.close(toast.id)
                      }}
                      className={`${BUTTON} ${i === 0 ? 'bg-primary text-primary-foreground hover:opacity-90' : 'border border-border bg-card text-card-foreground hover:bg-muted'}`}
                    >
                      {a.label}
                    </button>
                  ),
              )}
            </div>
          )}
        </div>
        <WithTooltip label="Dismiss">
          <Toast.Close
            aria-label="Dismiss"
            aria-hidden={false}
            className="flex size-7 shrink-0 items-center justify-center rounded-lg text-muted-foreground outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
          >
            <XIcon aria-hidden="true" className="size-[15px]" />
          </Toast.Close>
        </WithTooltip>
      </Toast.Content>
      {toast.timeout ? <Progress ms={toast.timeout} restart={toast.updateKey} /> : null}
    </Toast.Root>
  )
}

function List() {
  const { toasts } = Toast.useToastManager<ToastData>()
  // Base UI keeps the toasts over the limit in the list, marked `limited`: they are not drawn.
  // One that is closing still renders, because its Root removes it from the list when it finishes.
  // One with an `onClose` (a held delete) is closed instead of kept: being pushed out sends it.
  useEffect(() => {
    for (const t of toasts) if (t.limited && t.onClose) manager.close(t.id)
  }, [toasts])
  return toasts.filter((t) => !t.limited || t.transitionStatus === 'ending').map((t) => <Item key={t.id} toast={t} />)
}

/** The "Notifications" region. Mounted once, in `AppShell`; toasts come from `useToast`. */
export function Toaster() {
  return (
    <Toast.Provider toastManager={manager} limit={3}>
      <Toast.Portal>
        <Toast.Viewport className="fixed right-6 bottom-6 z-50 flex w-[400px] max-w-[calc(100vw-3rem)] flex-col gap-2 outline-none focus-visible:ring-3 focus-visible:ring-ring max-sm:inset-x-3 max-sm:bottom-32 max-sm:w-auto max-sm:max-w-none">
          <List />
        </Toast.Viewport>
      </Toast.Portal>
    </Toast.Provider>
  )
}
