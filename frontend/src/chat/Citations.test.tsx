import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { Citation } from './adapter'
import { Citations } from './Citations'
import { citationView } from './citationView'

const cite = (id: string, title: string, locator: string, text: string): Citation => ({
  id,
  document_id: `doc_${id}`,
  title,
  locator,
  text,
})

const render = (citations: Citation[], answer = '') =>
  renderToStaticMarkup(<Citations citations={citations} view={citationView(answer, citations, 'm1')} />)

describe('Citations', () => {
  it('renders one card per source with its number, title, locator and a chevron, collapsed', () => {
    const html = render(
      [
        cite('c1', 'Returns Policy', 'p. 1', 'Most items can be returned within 14 days.'),
        cite('c2', 'Employee Handbook', 'Leave > Annual Leave', '25 days of annual leave.'),
      ],
      'A [c1] and B [c2].',
    )

    expect(html).toContain('aria-label="Sources"')
    expect(html.match(/<li[ >]/g)).toHaveLength(2)
    expect(html.match(/<button[^>]*aria-expanded="false"/g)).toHaveLength(2)
    expect(html).toMatch(/<button[^>]*>.*?>1<.*?Returns Policy.*?p\. 1.*?<svg/)
    expect(html).toMatch(/Employee Handbook.*?Leave &gt; Annual Leave/)
    expect(html).not.toContain('<details')
    expect(html).not.toContain('<blockquote') // the passage shows only once the card is expanded
    expect(html).not.toContain('[c1]') // never the raw id
  })

  it('numbers cards by first use in the answer and puts uncited sources after', () => {
    const html = render(
      [cite('c1', 'One', 'p. 1', 't'), cite('c2', 'Two', 'p. 2', 't'), cite('c3', 'Three', 'p. 3', 't')],
      'First [c3], then [c2].',
    )

    expect(html).toMatch(/>1<.*?Three.*?>2<.*?Two.*?>3<.*?One/)
  })

  it('renders nothing for an empty list', () => {
    expect(render([])).toBe('')
  })

  it('escapes citation text', () => {
    const html = renderToStaticMarkup(
      <Citations citations={[cite('c1', 'T', 'p. 1', '<script>x</script>')]} view={citationView('', [cite('c1', 'T', 'p. 1', 'x')], 'm1')} />,
    )

    expect(html).not.toContain('<script>')
  })

  it('shows a source that is no longer indexed with the note, and its card cannot expand without a passage', () => {
    const html = render(
      [
        // the backend clears `text` when the document is deleted
        { id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: null, indexed: false },
        { id: 'c2', document_id: 'doc_2', title: 'Handbook', locator: 'p. 2', text: 'Kept.', indexed: true },
      ],
      '[c1] [c2]',
    )

    expect(html.match(/Source no longer indexed/g)).toHaveLength(1)
    expect(html.match(/<button/g)).toHaveLength(1) // only the card with a passage
    expect(html.match(/aria-expanded/g)).toHaveLength(1)
  })

  it('shows a text-less card in an id-bearing message as a plain row with no chevron', () => {
    const html = render([{ id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: null, indexed: true }], '[c1]')

    expect(html).toContain('Returns Policy')
    expect(html).not.toContain('<button')
    expect(html).not.toContain('<svg')
    expect(html).not.toContain('no longer indexed')
  })

  it('shows a chat saved before passages were stored as title and locator only, with no number or expansion', () => {
    const html = render([
      { id: null, document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: null, indexed: true },
      { document_id: 'doc_2', title: 'Handbook', locator: 'p. 2', indexed: false }, // the pre-#218 response shape
    ])

    expect(html).toContain('Returns Policy')
    expect(html).toContain('p. 2')
    expect(html).not.toContain('<button')
    expect(html).not.toContain('aria-expanded')
    expect(html).not.toContain('<svg')
    expect(html).not.toMatch(/>1</)
    expect(html.match(/Source no longer indexed/g)).toHaveLength(1)
  })
})
