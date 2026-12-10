import { createContext } from 'react'
import remarkGfm from 'remark-gfm'
import remarkParse from 'remark-parse'
import { unified } from 'unified'
import type { Citation } from './adapter'

/**
 * How one answer shows its `[cN]` markers, decided per message. `numbers` maps a citation id to its
 * chip number (1, 2, ... in order of first use); it is null when no citation has an id (a chat saved
 * before passages were kept), where markers are hidden and the cards are not expandable.
 */
export type CitationView = { messageId: string; numbers: Map<string, number> | null }

/** No view (a text rendered outside an answer): markers stay as written. */
export const CitationContext = createContext<CitationView | null>(null)

export function citationView(text: string, citations: Citation[], messageId: string): CitationView {
  // restore sends `id: null` (not absent) for these chats, hence `!= null`
  if (!citations.some((c) => c.id != null)) return { messageId, numbers: null }
  const known = new Set(citations.map((c) => c.id))
  const numbers = new Map<string, number>()
  // the rendering pass itself, over the same parse, so a marker in code claims no number
  rewriteMarkers(
    parser.parse(text) as Node,
    (id) => {
      if (!known.has(id)) return undefined
      if (!numbers.has(id)) numbers.set(id, numbers.size + 1)
      return numbers.get(id)
    },
    (n) => ({ type: 'text', value: String(n) }),
  )
  return { messageId, numbers }
}

/** The DOM id of source card `n`: the chip's link target. Per message, as a thread holds many answers. */
export const sourceDomId = (view: CitationView, n: number) => `source-${view.messageId}-${n}`

type Node = { type: string; value?: string; url?: string; children?: Node[]; data?: unknown }

const parser = unified().use(remarkParse).use(remarkGfm)

/**
 * Rewrites the `[cN]` markers in a tree's text nodes (never code, never inside a link). `resolve(id)`
 * gives the chip number, `null` hides the marker with the space before it, `undefined` leaves it as written.
 */
function rewriteMarkers(tree: Node, resolve: (id: string) => number | null | undefined, chip: (n: number) => Node) {
  const split = (node: Node): Node[] => {
    const out: Node[] = []
    let last = 0
    const text = node.value ?? ''
    for (const m of text.matchAll(/(\s?)\[(c\d+)\]/g)) {
      const n = resolve(m[2])
      if (n === undefined) continue // invented: stays as written
      if (m.index > last) out.push({ type: 'text', value: text.slice(last, m.index) })
      if (n !== null) {
        if (m[1]) out.push({ type: 'text', value: m[1] }) // a hidden marker takes its space away, a chip keeps it
        out.push(chip(n))
      }
      last = m.index + m[0].length
    }
    if (last === 0) return [node]
    if (last < text.length) out.push({ type: 'text', value: text.slice(last) })
    return out
  }
  const walk = (node: Node) => {
    if (!node.children) return
    node.children = node.children.flatMap((child) => {
      if (child.type === 'text') return split(child)
      if (child.type !== 'link') walk(child) // code and inline code have no children, so they are never touched
      return [child]
    })
  }
  walk(tree)
}

/** Remark plugin: a known marker becomes a link node to its card, a hidden one is dropped. */
export const remarkCitationChips = (view: CitationView) => () => (tree: Node) => {
  const { numbers } = view
  rewriteMarkers(
    tree,
    numbers ? (id) => numbers.get(id) : () => null,
    (n) => ({
      type: 'link',
      url: `#${sourceDomId(view, n)}`,
      // data-citation marks the link as a chip: the markdown `a` override keys on it, not on the href
      data: { hProperties: { dataCitation: n } },
      children: [{ type: 'text', value: String(n) }],
    }),
  )
}
