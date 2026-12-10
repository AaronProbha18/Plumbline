import { useState } from 'react'
import { ChevronDownIcon } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { Citation } from './adapter'
import { type CitationView, sourceDomId } from './citationView'

const row = 'flex w-full items-start gap-2 rounded-md px-2 py-1.5 text-start'

/** One source: number, title, locator and, when it has a passage to show, a chevron that expands it.
 *  `n` is null in a chat saved before passages were kept: title and locator only. */
function SourceCard({ c, n, view }: { c: Citation; n: number | null; view: CitationView }) {
  const [open, setOpen] = useState(false)
  const expandable = n != null && c.text != null
  const body = (
    <>
      {n != null && <span className="text-muted-foreground tabular-nums">{n}</span>}
      <span className="min-w-0 flex-1">
        <span className="text-foreground">{c.title}</span> <span className="text-muted-foreground">— {c.locator}</span>
        {c.indexed === false && <span className="block text-xs text-muted-foreground">Source no longer indexed</span>}
      </span>
      {expandable && (
        <ChevronDownIcon aria-hidden className={cn('mt-0.5 size-4 shrink-0 text-muted-foreground transition-transform', open && 'rotate-180')} />
      )}
    </>
  )
  const id = n != null ? sourceDomId(view, n) : undefined
  return (
    <li>
      {expandable ? (
        <button
          type="button"
          id={id}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
          className={cn(row, 'cursor-pointer hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring')}
        >
          {body}
        </button>
      ) : (
        <div id={id} tabIndex={id ? -1 : undefined} className={cn(row, 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring')}>
          {body}
        </div>
      )}
      {expandable && open && <blockquote className="mt-1 mb-2 ms-8 border-s-2 border-border ps-3 text-foreground">{c.text}</blockquote>}
    </li>
  )
}

/** Sources for one answer, one card each; chips in the answer link to them. Renders nothing when empty. */
export function Citations({ citations, view }: { citations: Citation[]; view: CitationView }) {
  if (citations.length === 0) return null
  const { numbers } = view
  // cited sources take their chip's number; the rest follow in list order
  const uncited = numbers ? citations.filter((c) => !(c.id && numbers.has(c.id))) : []
  const cards = citations.map((c) => ({ c, n: numbers ? ((c.id && numbers.get(c.id)) || numbers.size + 1 + uncited.indexOf(c)) : null }))
  if (numbers) cards.sort((a, b) => a.n! - b.n!)
  return (
    <section className="mt-3 border-t border-border pt-2 text-sm" aria-label="Sources">
      <ol className="space-y-1">
        {cards.map(({ c, n }, i) => (
          <SourceCard key={c.id ?? i} c={c} n={n} view={view} />
        ))}
      </ol>
    </section>
  )
}
