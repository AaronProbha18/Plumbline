import type { Collection } from './api'

/** What the Documents list shows: everything, documents in no collection, or one collection's id. */
export type Selection = 'all' | 'unsorted' | (string & {})

const item =
  'flex w-full items-center justify-between gap-2 rounded-md px-3 py-1.5 text-start text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'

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
  return (
    <nav aria-label="Collections" className="md:w-56 md:shrink-0">
      <ul className="flex flex-col gap-0.5">
        {entries.map((e) => (
          <li key={e.key}>
            <button
              type="button"
              aria-label={`${e.name}, ${e.count} ${e.count === 1 ? 'document' : 'documents'}`}
              aria-current={e.key === selected ? 'true' : undefined}
              onClick={() => onSelect(e.key)}
              className={`${item} ${e.key === selected ? 'bg-muted font-medium text-foreground' : 'text-muted-foreground hover:bg-muted'}`}
            >
              <span className="min-w-0 truncate">{e.name}</span>
              <span>{e.count}</span>
            </button>
          </li>
        ))}
      </ul>
      <p role="status" aria-live="polite" className="sr-only">
        Showing {selectionName(selected, collections)}
      </p>
    </nav>
  )
}
