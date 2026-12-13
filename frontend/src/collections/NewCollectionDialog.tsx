import { Dialog } from '@base-ui/react/dialog'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { toasts } from '../toast/useToast'
import { createCollection } from './api'
import { field } from './CollectionActions'
import { saveMessage } from './saveMessage'

type Props = {
  /** The title of the document the new collection is for; null while closed. */
  title: string | null
  onClose: () => void
  /** Called with the new collection's id once it is created. */
  onCreate: (collectionId: string) => Promise<void>
}

/** Names a new collection from a document row's menu; the document is added to it. */
export function NewCollectionDialog({ title, onClose, onCreate }: Props) {
  const [name, setName] = useState('')
  const [error, setError] = useState('')

  function close() {
    setName('')
    setError('')
    onClose()
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    await create()
  }

  async function create() {
    try {
      const result = await createCollection(name)
      setError(saveMessage(result)) // validation (duplicate, invalid name) stays next to the field
      if (result.kind !== 'saved') return
      await onCreate(result.collection.id)
      toasts.show({ variant: 'success', title: `Created '${result.collection.name}'`, detail: `Added '${title}' to it.` })
    } catch {
      toasts.show({
        variant: 'error',
        key: 'collection-save-failed',
        title: `Couldn't create '${name}'`,
        detail: 'Check the connection and try again.',
        actions: [{ label: 'Try again', onClick: () => void create() }],
      })
      return
    }
    close()
  }

  return (
    <Dialog.Root open={title !== null} onOpenChange={(next) => !next && close()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 bg-foreground/40" />
        <Dialog.Popup className="fixed left-1/2 top-1/2 w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 rounded-lg border border-border bg-background p-4 text-foreground shadow-lg">
          <Dialog.Title className="text-base font-semibold">New collection for "{title}"</Dialog.Title>
          <form onSubmit={submit} className="mt-3 flex flex-col gap-2">
            <label className="flex flex-col gap-1 text-sm font-medium">
              Collection name
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                aria-invalid={error ? true : undefined}
                className={field}
              />
            </label>
            <p role="status" aria-live="polite" className="min-h-5 text-sm text-destructive">
              {error}
            </p>
            <div className="flex justify-end gap-2">
              <Dialog.Close render={<Button type="button" variant="outline" size="sm" />}>Cancel</Dialog.Close>
              <Button type="submit" size="sm">
                Create
              </Button>
            </div>
          </form>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
