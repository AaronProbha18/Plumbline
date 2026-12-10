import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { Citations } from './Citations'

const cite = (id: string, title: string, locator: string, text: string) => ({
  id,
  document_id: `doc_${id}`,
  title,
  locator,
  text,
})

describe('Citations', () => {
  it('renders title, locator and cited text for each citation', () => {
    const html = renderToStaticMarkup(
      <Citations
        citations={[
          cite('c1', 'Returns Policy', 'p. 1', 'Most items can be returned within 14 days.'),
          cite('c2', 'Employee Handbook', 'Leave > Annual Leave', '25 days of annual leave.'),
        ]}
      />,
    )

    expect(html).toContain('aria-label="Sources"')
    expect(html.match(/<li[ >]/g)).toHaveLength(2)
    expect(html).toMatch(/<details><summary[^>]*>\[c1\] Returns Policy — p\. 1<\/summary>/)
    expect(html).toMatch(/<details><summary[^>]*>\[c2\] Employee Handbook — Leave &gt; Annual Leave<\/summary>/)
    expect(html).toMatch(/<blockquote[^>]*>Most items can be returned within 14 days\.<\/blockquote>/)
  })

  it('renders nothing for an empty list', () => {
    expect(renderToStaticMarkup(<Citations citations={[]} />)).toBe('')
  })

  it('escapes citation text', () => {
    const html = renderToStaticMarkup(<Citations citations={[cite('c1', 'T', 'p. 1', '<script>x</script>')]} />)

    expect(html).not.toContain('<script>')
    expect(html).toContain('&lt;script&gt;')
  })

  it('expands a restored citation that kept its passage, like a live one', () => {
    const html = renderToStaticMarkup(
      <Citations
        citations={[
          { id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: 'Within 14 days.', indexed: true },
        ]}
      />,
    )

    expect(html).toMatch(/<details><summary[^>]*>\[c1\] Returns Policy — p\. 1<\/summary>/)
    expect(html).toMatch(/<blockquote[^>]*>Within 14 days\.<\/blockquote>/)
    expect(html).not.toContain('no longer indexed')
  })

  it('shows a restored citation saved without a passage as a plain row, with nothing to expand', () => {
    const html = renderToStaticMarkup(
      <Citations
        citations={[{ id: null, document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: null, indexed: true }]}
      />,
    )

    expect(html).toContain('Returns Policy — p. 1')
    expect(html).not.toContain('<details')
    expect(html).not.toContain('no longer indexed')
  })

  it('notes a source that is no longer indexed, and keeps the citation without a passage', () => {
    const html = renderToStaticMarkup(
      <Citations
        citations={[
          // the backend clears `text` when the document is deleted
          { id: 'c1', document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1', text: null, indexed: false },
          { document_id: 'doc_2', title: 'Handbook', locator: 'p. 2', indexed: true },
        ]}
      />,
    )

    expect(html).not.toContain('<details')
    expect(html.match(/Source no longer indexed/g)).toHaveLength(1)
    expect(html).toMatch(/Returns Policy — p\. 1<\/span><span[^>]*>Source no longer indexed/)
  })
})
