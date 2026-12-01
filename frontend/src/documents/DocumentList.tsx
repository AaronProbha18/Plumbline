import { Button } from '@/components/ui/button'
import type { Collection } from '../collections/api'
import { RowMenu } from '../collections/RowMenu'
import type { DocumentSummary } from './api'

/** Indexed documents in the order given (newest first from the API). */
export function DocumentList({
  documents,
  onDelete,
  collections = [],
  onToggle = () => {},
  onNewCollection = () => {},
}: {
  documents: DocumentSummary[]
  onDelete: (document: DocumentSummary) => void
  /** Every collection, for each row's menu. */
  collections?: Collection[]
  onToggle?: (document: DocumentSummary, collection: Collection, member: boolean) => void
  onNewCollection?: (document: DocumentSummary) => void
}) {
  if (documents.length === 0) {
    return <p className="text-sm text-muted-foreground">No documents yet. Upload a PDF or DOCX to get started.</p>
  }
  return (
    <ul className="divide-y divide-border">
      {documents.map((d) => (
        <li key={d.document_id} className="flex items-center gap-3 py-2">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{d.title}</p>
            <p className="text-sm text-muted-foreground">
              {d.connector.toUpperCase()} · <time dateTime={d.created_at}>{new Date(d.created_at).toLocaleDateString()}</time>
            </p>
            {d.collections.length > 0 && (
              <ul aria-label={`Collections of ${d.title}`} className="mt-1 flex flex-wrap gap-1">
                {d.collections.map((c) => (
                  <li key={c.id} className="rounded-full bg-muted px-2 py-0.5 text-xs text-foreground">
                    {c.name}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <RowMenu
            title={d.title}
            collections={collections}
            memberOf={d.collections.map((c) => c.id)}
            onToggle={(c, member) => onToggle(d, c, member)}
            onNew={() => onNewCollection(d)}
          />
          <Button variant="ghost" size="sm" aria-label={`Delete ${d.title}`} onClick={() => onDelete(d)}>
            Delete
          </Button>
        </li>
      ))}
    </ul>
  )
}
