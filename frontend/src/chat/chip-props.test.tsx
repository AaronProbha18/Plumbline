import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it, vi } from 'vitest'
import { TextMessagePartProvider } from '@assistant-ui/react'
import { MarkdownText } from '@/components/assistant-ui/elements/markdown-text'
import type { Citation } from './adapter'
import { CitationContext, citationView } from './citationView'

const seen: Record<string, unknown>[] = []
// Stands in for the chip to see exactly what the markdown `a` override passes it.
vi.mock('./CitationChip', () => ({
  CitationChip: (props: Record<string, unknown>) => {
    seen.push(props)
    return <b data-chip />
  },
}))

it('hands each chip its number, the source title and the locator as props', () => {
  const citations: Citation[] = [
    { id: 'c1', document_id: 'd1', title: 'Handbook', locator: 'p. 2' },
    { id: 'c2', document_id: 'd2', title: 'Returns Policy', locator: 'Leave > Annual' },
  ]
  const text = 'A [c2], B [c1].'
  renderToStaticMarkup(
    <CitationContext.Provider value={citationView(text, citations, 'm1')}>
      <TextMessagePartProvider text={text} isRunning={false}>
        <MarkdownText />
      </TextMessagePartProvider>
    </CitationContext.Provider>,
  )

  expect(seen.map((p) => [p.number, p.title, p.locator])).toEqual([
    [1, 'Returns Policy', 'Leave > Annual'],
    [2, 'Handbook', 'p. 2'],
  ])
})
