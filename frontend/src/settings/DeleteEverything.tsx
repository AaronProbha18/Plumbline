import { AlertDialog } from '@base-ui/react/alert-dialog'
import { useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { CONFIRM_PHRASE, deleteEverything } from './api'

const FAILURE = "Couldn't delete your data. Try again."

type Props = {
  includeDocuments: boolean
  /** After the delete succeeded. */
  onDeleted?: (includeDocuments: boolean) => void
}

/** The Delete everything button and its confirm: an alert dialog where the person types the phrase to enable deletion. */
export function DeleteEverything({ includeDocuments, onDeleted }: Props) {
  const [open, setOpen] = useState(false)
  const [typed, setTyped] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const field = useRef<HTMLInputElement>(null)

  function show() {
    setTyped('')
    setError('')
    setOpen(true)
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (typed !== CONFIRM_PHRASE || busy) return
    setBusy(true)
    try {
      await deleteEverything(includeDocuments)
    } catch {
      setError(FAILURE)
      setBusy(false)
      return
    }
    setBusy(false)
    setOpen(false)
    onDeleted?.(includeDocuments)
  }

  return (
    <>
      <Button type="button" variant="destructive" aria-haspopup="dialog" onClick={show} className="w-fit">
        Delete everything
      </Button>
      {/* Not closable while the request runs: closing would not cancel it. */}
      <AlertDialog.Root open={open} onOpenChange={(next) => !busy && setOpen(next)}>
        <AlertDialog.Portal>
          <AlertDialog.Backdrop className="fixed inset-0 bg-foreground/40" />
          <AlertDialog.Popup
            initialFocus={field}
            className="fixed left-1/2 top-1/2 w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-border bg-background p-6 text-foreground shadow-lg"
          >
            <form onSubmit={submit} className="flex flex-col gap-4">
              <div>
                <AlertDialog.Title className="text-lg font-semibold">Delete everything?</AlertDialog.Title>
                <AlertDialog.Description className="mt-1.5 text-sm leading-normal text-muted-foreground">
                  This permanently deletes your chats, feedback, unanswered questions and re-check history. There is no undo.
                  {includeDocuments && ' Your documents, their indexed passages and starter questions are deleted too.'}
                </AlertDialog.Description>
              </div>
              <label className="flex flex-col gap-1.5 text-sm font-semibold">
                Type "{CONFIRM_PHRASE}" to confirm
                <input
                  ref={field}
                  value={typed}
                  onChange={(e) => setTyped(e.target.value)}
                  autoComplete="off"
                  autoCapitalize="off"
                  spellCheck={false}
                  className="rounded-md border border-border bg-background px-3 py-1.5 text-sm font-normal focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                />
              </label>
              <p role="status" aria-live="polite" className="min-h-5 text-sm text-destructive">
                {error}
              </p>
              <div className="flex justify-end gap-2">
                <AlertDialog.Close render={<Button type="button" variant="outline" disabled={busy} />}>Cancel</AlertDialog.Close>
                <Button type="submit" variant="destructive" disabled={typed !== CONFIRM_PHRASE || busy}>
                  Delete everything
                </Button>
              </div>
            </form>
          </AlertDialog.Popup>
        </AlertDialog.Portal>
      </AlertDialog.Root>
    </>
  )
}
