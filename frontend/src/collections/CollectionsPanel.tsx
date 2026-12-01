import type { Collection } from './api'

/** What the Documents list shows: everything, documents in no collection, or one collection's id. */
export type Selection = 'all' | 'unsorted' | (string & {})

const ICON_DOC = 'M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5'
const ICON_FOLDER = 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z'

function Icon({ path }: { path: string }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="shrink-0">
      <path d={path} />
    </svg>
  )
}

const item =
  'flex min-h-9 w-full items-center gap-2.5 rounded-lg px-2.5 text-start text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

/** The name of the current selection, for the announcement. */
function selectionName(selected: Selection, collections: Collection[]): string {
  if (selected === 'all') return 'All documents'
  if (selected === 'unsorted') return 'Unsorted'
  return collections.find((c) => c.id === selected)?.name ?? 'All documents'
}

type Props = {
  collections: Collection[]
  total: number
  unsorted: number
  selected: Selection
  onSelect: (selection: Selection) => void
}

/** All documents, each collection with its count, and Unsorted. The current one is `aria-current` and announced. */
export function CollectionsPanel({ collections, total, unsorted, selected, onSelect }: Props) {
  const entries: { key: Selection; name: string; count: number }[] = [
    { key: 'all', name: 'All documents', count: total },
    ...collections.map((c) => ({ key: c.id, name: c.name, count: c.document_count })),
    { key: 'unsorted', name: 'Unsorted', count: unsorted },
  ]
  const row = (e: (typeof entries)[number]) => (
    <li key={e.key} className={e.key === 'unsorted' ? 'mt-1 border-t border-border pt-1' : undefined}>
      <button
        type="button"
        aria-label={`${e.name}, ${e.count} ${e.count === 1 ? 'document' : 'documents'}`}
        aria-current={e.key === selected ? 'true' : undefined}
        onClick={() => onSelect(e.key)}
        className={`${item} ${e.key === selected ? 'bg-muted font-semibold text-foreground' : e.key === 'unsorted' ? 'text-muted-foreground hover:bg-muted' : 'text-foreground hover:bg-muted'}`}
      >
        <Icon path={e.key === 'all' ? ICON_DOC : ICON_FOLDER} />
        <span className="min-w-0 flex-1 truncate">{e.name}</span>
        <span className="text-xs font-normal text-muted-foreground">{e.count}</span>
      </button>
    </li>
  )
  return (
    <nav aria-label="Collections">
      <ul className="flex flex-col gap-0.5">{row(entries[0])}</ul>
      <p aria-hidden="true" className="mx-2.5 mt-3.5 mb-1 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase">
        Collections
      </p>
      <ul className="flex flex-col gap-0.5">{entries.slice(1).map(row)}</ul>
      <p role="status" aria-live="polite" className="sr-only">
        Showing {selectionName(selected, collections)}
      </p>
    </nav>
  )
}
