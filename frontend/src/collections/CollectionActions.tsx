import { AlertDialog } from '@base-ui/react/alert-dialog'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { holdDelete } from '../toast/holdDelete'
import { toasts } from '../toast/useToast'
import { type Collection, type SaveResult, collectionUrl, createCollection, renameCollection } from './api'
import { setHeld } from './held'
import { saveMessage } from './saveMessage'

export const field =
  'rounded-md border border-border bg-background px-3 py-1.5 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

type Props = {
  /** The selected collection; Rename and Delete apply to it. Null for All documents and Unsorted. */
  current: Collection | null
  /** Called after any change so the lists reload; `select` is the collection to show next. */
  onChanged: (select?: string) => void
}

/** New, Rename and Delete (with confirmation) for collections, showing 409 and 422 errors inline. */
export function CollectionActions({ current, onChanged }: Props) {
  const [mode, setMode] = useState<'new' | 'rename' | null>(null)
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [confirming, setConfirming] = useState(false)

  function open(next: 'new' | 'rename') {
    setMode(next)
    setName(next === 'rename' ? (current?.name ?? '') : '')
    setError('')
  }

  async function save() {
    const renaming = mode === 'rename' && current
    const before = current?.name
    let result: SaveResult
    try {
      result = renaming ? await renameCollection(current.id, name) : await createCollection(name)
    } catch {
      toasts.show({
        variant: 'error',
        key: 'collection-save-failed',
        title: renaming ? `Couldn't rename '${before}'` : `Couldn't create '${name}'`,
        detail: 'Check the connection and try again.',
        actions: [{ label: 'Try again', onClick: () => void save() }],
      })
      return
    }
    setError(saveMessage(result)) // validation (duplicate, invalid name) stays next to the field
    if (result.kind === 'saved') {
      toasts.show({ variant: 'success', title: renaming ? `Renamed '${before}' to '${result.collection.name}'` : `Created '${result.collection.name}'` })
      setMode(null)
      onChanged(result.collection.id)
    }
  }

  /** Hidden at once everywhere it can be chosen, deleted after 10 s unless Undo is pressed. */
  function confirmDelete() {
    if (!current) return
    setConfirming(false)
    const { id, name } = current
    setError('')
    holdDelete({
      key: `collection:${id}`,
      url: collectionUrl(id),
      title: `Deleted '${name}'`,
      failedTitle: `Couldn't delete '${name}'`,
      hide: () => setHeld(id, true),
      unhide: () => setHeld(id, false),
      onDeleted: () => onChanged(), // the lists reload: counts and the chips on the rows
    })
  }

  return (
    <div className="mt-3 flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" onClick={() => open('new')}>
          New collection
        </Button>
        {current && (
          <>
            <Button variant="outline" size="sm" aria-label={`Rename ${current.name}`} onClick={() => open('rename')}>
              Rename
            </Button>
            <Button variant="destructive" size="sm" aria-label={`Delete ${current.name}`} onClick={() => setConfirming(true)}>
              Delete
            </Button>
          </>
        )}
      </div>
      {mode && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void save()
          }}
          className="flex flex-col gap-2">
          <label className="flex flex-col gap-1 text-sm font-medium">
            {mode === 'rename' ? 'New name' : 'Collection name'}
            <input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              aria-invalid={error ? true : undefined}
              className={field}
            />
          </label>
          <div className="flex gap-2">
            <Button type="submit" size="sm">
              {mode === 'rename' ? 'Save' : 'Create'}
            </Button>
            <Button type="button" variant="ghost" size="sm" onClick={() => setMode(null)}>
              Cancel
            </Button>
          </div>
        </form>
      )}
      <p role="status" aria-live="polite" className="min-h-5 text-sm text-destructive">
        {error}
      </p>

      <AlertDialog.Root open={confirming} onOpenChange={setConfirming}>
        <AlertDialog.Portal>
          <AlertDialog.Backdrop className="fixed inset-0 bg-foreground/40" />
          <AlertDialog.Popup className="fixed left-1/2 top-1/2 w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 rounded-lg border border-border bg-background p-4 text-foreground shadow-lg">
            <AlertDialog.Title className="text-base font-semibold">Delete "{current?.name}"?</AlertDialog.Title>
            <AlertDialog.Description className="mt-1 text-sm text-muted-foreground">
              The documents stay; any left in no collection show as Unsorted.
            </AlertDialog.Description>
            <div className="mt-4 flex justify-end gap-2">
              <AlertDialog.Close render={<Button variant="outline" size="sm" />}>Cancel</AlertDialog.Close>
              <Button variant="destructive" size="sm" onClick={confirmDelete}>
                Delete
              </Button>
            </div>
          </AlertDialog.Popup>
        </AlertDialog.Portal>
      </AlertDialog.Root>
    </div>
  )
}
