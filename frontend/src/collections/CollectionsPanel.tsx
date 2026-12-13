import type { Collection } from './api'
import { Icon } from './Icon'

/** What the Documents list shows: everything, documents in no collection, or one collection's id. */
export type Selection = 'all' | 'unsorted' | (string & {})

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
        <Icon name={e.key === 'all' ? 'doc' : 'folder'} />
        <span className="min-w-0 flex-1 truncate">{e.name}</span>
        <span className="text-xs font-normal text-muted-foreground">{e.count}</span>
      </button>
    </li>
  )
  return (
    <nav aria-label="Collections">
      <ul className="flex flex-col gap-0.5">{row(entries[0])}</ul>
      <p aria-hidden="true" className="mx-2.5 mt-3.5 mb-1 text-caption font-semibold tracking-wider text-muted-foreground uppercase">
        Collections
      </p>
      <ul className="flex flex-col gap-0.5">{entries.slice(1).map(row)}</ul>
      <p role="status" aria-live="polite" className="sr-only">
        Showing {selectionName(selected, collections)}
      </p>
    </nav>
  )
}
