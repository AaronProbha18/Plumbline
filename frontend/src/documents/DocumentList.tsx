import { Button } from '@/components/ui/button'
import type { Collection } from '../collections/api'
import { RowMenu } from '../collections/RowMenu'
import type { DocumentSummary } from './api'

function Icon({ path }: { path: string }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="shrink-0">
      <path d={path} />
    </svg>
  )
}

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
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full min-w-[40rem] border-collapse text-sm">
        <thead className="bg-muted/40 text-start text-xs font-semibold tracking-wider text-muted-foreground uppercase">
          <tr>
            <th scope="col" className="px-4 py-2.5 text-start font-semibold">Title</th>
            <th scope="col" className="px-4 py-2.5 text-start font-semibold">Type</th>
            <th scope="col" className="px-4 py-2.5 text-start font-semibold">Collections</th>
            <th scope="col" className="px-4 py-2.5 text-start font-semibold">Added</th>
            <th scope="col" className="px-4 py-2.5 text-end font-semibold">Actions</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((d) => (
            <tr key={d.document_id} className="border-t border-border">
              <td className="px-4 py-2 font-medium">
                <span className="flex items-center gap-2.5">
                  <Icon path="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5" />
                  <span className="min-w-0 break-words">{d.title}</span>
                </span>
              </td>
              <td className="px-4 py-2">
                <span className="rounded-full bg-muted px-2 py-0.5 text-xs font-medium text-foreground">{d.connector.toUpperCase()}</span>
              </td>
              <td className="px-4 py-2">
                {d.collections.length > 0 ? (
                  <ul aria-label={`Collections of ${d.title}`} className="flex flex-wrap gap-1">
                    {d.collections.map((c) => (
                      <li key={c.id} className="rounded-full bg-muted px-2 py-0.5 text-xs text-foreground">
                        {c.name}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <span className="text-muted-foreground">Unsorted</span>
                )}
              </td>
              <td className="px-4 py-2 whitespace-nowrap text-muted-foreground">
                <time dateTime={d.created_at}>{new Date(d.created_at).toLocaleDateString()}</time>
              </td>
              <td className="px-4 py-2">
                <div className="flex justify-end gap-1">
                  <RowMenu
                    title={d.title}
                    collections={collections}
                    memberOf={d.collections.map((c) => c.id)}
                    onToggle={(c, member) => onToggle(d, c, member)}
                    onNew={() => onNewCollection(d)}
                  />
                  <Button variant="ghost" size="icon-lg" aria-label={`Delete ${d.title}`} onClick={() => onDelete(d)}>
                    <Icon path="M4 7h16M10 11v6M14 11v6M6 7l1 13a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-13M9 7V4h6v3" />
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
