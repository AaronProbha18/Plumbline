import { AlertDialog } from '@base-ui/react/alert-dialog'
import { useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { PageBody, PageHeader } from '../shell/PageHeader'
import { type Collection, setMembership } from '../collections/api'
import { CollectionActions } from '../collections/CollectionActions'
import { CollectionsPanel, type Selection } from '../collections/CollectionsPanel'
import { Icon } from '../collections/Icon'
import { NewCollectionDialog } from '../collections/NewCollectionDialog'
import { useCollections } from '../collections/useCollections'
import { useConnectors } from '../connectors/useConnectors'
import { type UploadOutcome, uploadDocument } from '../upload/api'
import type { DocumentSummary } from './api'
import { DocumentList } from './DocumentList'
import { type TypeFilter, description, filterBySelection, filterDocuments, uploadAndRefresh } from './pageLogic'

const FAILED: UploadOutcome['kind'][] = ['unsupported', 'unreadable', 'embedding-mismatch', 'error']
const TYPES: [TypeFilter, string][] = [
  ['all', 'All'],
  ['pdf', 'PDF'],
  ['docx', 'Word'],
]
const field =
  'rounded-md border border-border bg-background px-3 py-1.5 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

type Props = {
  documents: DocumentSummary[]
  message: string
  refresh: () => void
  remove: (document: DocumentSummary) => Promise<void>
}

/** Documents page: collections panel, upload, search by title, filter by type, list with delete + confirm. */
export function DocumentsPage({ documents, message, refresh, remove }: Props) {
  const [query, setQuery] = useState('')
  const [type, setType] = useState<TypeFilter>('all')
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const [outcome, setOutcome] = useState<UploadOutcome | null>(null)
  const [pending, setPending] = useState<DocumentSummary | null>(null)
  const { collections, message: collectionsMessage, refresh: refreshCollections } = useCollections()
  const { connectors } = useConnectors()
  const [newFor, setNewFor] = useState<DocumentSummary | null>(null)
  const [actionMessage, setActionMessage] = useState('')
  const [chosen, setChosen] = useState<Selection>('all')
  // A collection that no longer exists falls back to everything.
  const selected = collections.some((c) => c.id === chosen) || chosen === 'unsorted' ? chosen : 'all'

  async function send(file: File) {
    setBusy(true)
    const inCollection = selected === 'all' || selected === 'unsorted' ? undefined : selected
    setOutcome(await uploadAndRefresh(file, reloadBoth, (f, c) => uploadDocument(f, c, connectors?.flatMap((k) => k.extensions)), inCollection))
    setBusy(false)
  }

  async function onUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget
    const file = input.files?.[0]
    if (!file) return
    await send(file)
    input.value = '' // allow re-uploading the same file
  }

  function reloadBoth() {
    refreshCollections()
    refresh()
  }

  async function toggle(document: DocumentSummary, collection: Collection, member: boolean) {
    try {
      await setMembership(collection.id, document.document_id, member)
      setActionMessage('')
    } catch {
      setActionMessage("Couldn't change the collections. Try again.")
    }
    reloadBoth()
  }

  function confirmDelete() {
    if (!pending) return
    const target = pending
    setPending(null)
    void remove(target)
  }

  const inSelection = filterBySelection(documents, selected)
  const shown = filterDocuments(inSelection, query, type)
  const emptyCollection = collections.find((c) => c.id === selected && inSelection.length === 0 && !query.trim())
  const failed = !busy && outcome !== null && FAILED.includes(outcome.kind)

  return (
    <>
      <PageHeader
        title="Documents"
        description={description(documents.length, collections.length)}
        action={
          <Button disabled={busy} onClick={() => fileInput.current?.click()}>
            <Icon name="upload" />
            Upload
          </Button>
        }
      />
      <PageBody className="flex flex-col gap-6 md:flex-row">
        <div className="md:w-56 md:shrink-0">
          <CollectionsPanel
            collections={collections}
            total={documents.length}
            unsorted={documents.filter((d) => d.collections.length === 0).length}
            selected={selected}
            onSelect={setChosen}
          />
          <CollectionActions
            current={collections.find((c) => c.id === selected) ?? null}
            onChanged={(select) => {
              if (select) setChosen(select)
              reloadBoth() // the chips on the rows carry collection names
            }}
          />
        </div>
        <div className="min-w-0 max-w-[44rem] flex-1">
          {/* The one picker: the header Upload button opens this input, which is never shown or tabbed to. The strip is a drop target only; the button is its keyboard alternative. */}
          <input
            ref={fileInput}
            aria-label="Upload a PDF or Word document"
            type="file"
            accept=".pdf,.docx"
            onChange={onUpload}
            disabled={busy}
            tabIndex={-1}
            className="hidden"
          />
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setDragging(!busy)
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault()
              setDragging(false)
              const file = e.dataTransfer.files[0]
              if (file && !busy) void send(file)
            }}
            className={`flex items-center gap-2 rounded-lg border border-dashed px-4 py-2.5 text-sm text-muted-foreground ${dragging ? 'border-ring bg-muted' : 'border-border bg-muted/40'}`}
          >
            <Icon name="upload" />
            Drop a PDF or Word document here, or use Upload. Plumbline answers only from indexed documents.
          </div>
          <p
            role="status"
            aria-live="polite"
            className={`mt-1 min-h-5 text-sm ${failed ? 'text-destructive' : 'text-muted-foreground'}`}
          >
            {busy ? 'Uploading…' : (outcome?.message ?? '')}
          </p>

          <div className="my-4 flex flex-wrap items-center gap-3">
            <label className="relative flex min-w-56 flex-1 items-center">
              <span className="sr-only">Search</span>
              <Icon name="search" className="pointer-events-none absolute start-3 text-muted-foreground" />
              <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search documents" className={`${field} w-full ps-9`} />
            </label>
            <div role="group" aria-label="Filter by type" className="inline-flex rounded-lg border border-border p-0.5">
              {TYPES.map(([value, name]) => {
                const count = value === 'all' ? inSelection.length : inSelection.filter((d) => d.connector === value).length
                return (
                  <button
                    key={value}
                    type="button"
                    aria-pressed={type === value}
                    onClick={() => setType(value)}
                    className={`min-h-8 rounded-md px-3 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring ${type === value ? 'bg-muted font-semibold text-foreground' : 'text-muted-foreground hover:bg-muted'}`}
                  >
                    {name} {count}
                  </button>
                )
              })}
            </div>
          </div>

          {emptyCollection ? (
            <p className="text-sm text-muted-foreground">
              No documents in {emptyCollection.name} yet. Add them from All documents with the collection button.
            </p>
          ) : documents.length > 0 && shown.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No documents match.{' '}
              {query && (
                <Button variant="link" size="sm" className="h-auto p-0" onClick={() => setQuery('')}>
                  Clear search
                </Button>
              )}
            </p>
          ) : (
            <DocumentList
              documents={shown}
              onDelete={setPending}
              collections={collections}
              onToggle={toggle}
              onNewCollection={setNewFor}
            />
          )}
          <p role="status" aria-live="polite" className="mt-2 min-h-5 text-sm text-destructive">
            {message || collectionsMessage || actionMessage}
          </p>

          <NewCollectionDialog
            title={newFor?.title ?? null}
            onClose={() => setNewFor(null)}
            onCreate={async (id) => {
              if (newFor) await setMembership(id, newFor.document_id, true)
              reloadBoth()
            }}
          />

          <AlertDialog.Root open={pending !== null} onOpenChange={(next) => !next && setPending(null)}>
            <AlertDialog.Portal>
              <AlertDialog.Backdrop className="fixed inset-0 bg-foreground/40" />
              <AlertDialog.Popup className="fixed left-1/2 top-1/2 w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 rounded-lg border border-border bg-background p-4 text-foreground shadow-lg">
                <AlertDialog.Title className="text-base font-semibold">Delete "{pending?.title}"?</AlertDialog.Title>
                <AlertDialog.Description className="mt-1 text-sm text-muted-foreground">
                  It will no longer be used in answers.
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
      </PageBody>
    </>
  )
}
