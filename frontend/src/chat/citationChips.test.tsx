import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { TextMessagePartProvider } from '@assistant-ui/react'
import { MarkdownText } from '@/components/assistant-ui/elements/markdown-text'
import type { Citation } from './adapter'
import { CitationContext, citationView } from './citationView'

const cite = (id: string | null | undefined, title = 'Handbook', locator = 'p. 2'): Citation => ({
  id,
  document_id: `doc_${id}`,
  title,
  locator,
})

// One answer's text as the markdown component renders it, with the message's citation rule in context.
const render = (text: string, citations: Citation[]) =>
  renderToStaticMarkup(
    <CitationContext.Provider value={citationView(text, citations, 'm1')}>
      <TextMessagePartProvider text={text} isRunning={false}>
        <MarkdownText />
      </TextMessagePartProvider>
    </CitationContext.Provider>,
  )

const chips = (html: string) => [...html.matchAll(/<a [^>]*aria-label="Source (\d+)"[^>]*>(.*?)<\/a>/g)].map((m) => [m[1], m[2]])

describe('citation chips', () => {
  it('renders each marker of a live answer as a numbered "Source N" link and never shows the raw id', () => {
    const html = render('Returns take 14 days [c1]. Leave is 25 days [c2].', [cite('c1'), cite('c2')])

    expect(chips(html)).toEqual([
      ['1', '1'],
      ['2', '2'],
    ])
    expect(html).toMatch(/<a [^>]*href="#source-m1-1"/)
    expect(html).not.toContain('[c1]')
    expect(html).not.toContain('[c2]')
    expect(html).not.toContain('>c1<')
  })

  it('numbers by first use, not by id, and reuses the number for a repeated marker', () => {
    const html = render('First [c2], then [c1], and again [c2].', [cite('c1'), cite('c2')])

    expect(chips(html)).toEqual([
      ['1', '1'],
      ['2', '2'],
      ['1', '1'],
    ])
    expect(html.match(/href="#source-m1-1"/g)).toHaveLength(2) // c2 was used first and is Source 1, both times
  })

  it('leaves a marker the model invented as plain text when the message has ids', () => {
    const html = render('Real [c1] and invented [c7].', [cite('c1')])

    expect(chips(html)).toEqual([['1', '1']])
    expect(html).toContain('[c7]')
  })

  it('hides the markers of a chat saved before passages were stored, where restore sends id: null', () => {
    const html = render('Within 14 days [c1]. Also see [c2].', [cite(null), cite(null)])

    expect(chips(html)).toEqual([])
    expect(html).not.toContain('[c1]')
    expect(html).not.toContain('[c2]')
    expect(html).toContain('Within 14 days.') // the space before a hidden marker goes with it
  })

  it('treats an absent id like null, as the pre-#218 response shape has none', () => {
    const old = { document_id: 'doc_1', title: 'Returns Policy', locator: 'p. 1' }
    const html = render('Within 14 days [c1].', [old])

    expect(chips(html)).toEqual([])
    expect(html).not.toContain('[c1]')
  })

  it('renders a restored answer that kept its passages like a live one', () => {
    const html = render('Within 14 days [c1].', [{ ...cite('c1'), text: 'Within 14 days.', indexed: true }])

    expect(chips(html)).toEqual([['1', '1']])
  })

  it('leaves markers inside code as written', () => {
    const html = render('Use `[c1]` as written [c1].', [cite('c1')])

    expect(html).toMatch(/<code[^>]*>\[c1\]<\/code>/)
    expect(chips(html)).toEqual([['1', '1']])
  })

  it('shows markers as written outside a citation context (no message around the text)', () => {
    const html = renderToStaticMarkup(
      <TextMessagePartProvider text="Plain [c1]." isRunning={false}>
        <MarkdownText />
      </TextMessagePartProvider>,
    )

    expect(html).toContain('[c1]')
    expect(chips(html)).toEqual([])
  })

  it('renders a model-written link to a #source- anchor as a plain link, not a chip', () => {
    const html = render('See [the handbook](#source-m1-1) and [c1].', [cite('c1')])

    expect(html).toMatch(/<a [^>]*href="#source-m1-1"[^>]*>the handbook<\/a>/)
    expect(html).not.toMatch(/aria-label="Source[^"]*"[^>]*>the handbook/)
    expect(chips(html)).toEqual([['1', '1']]) // only the real marker is a chip
  })

  it('does not let a marker inside code claim a number', () => {
    const text = 'Write `[c1]` like so [c2].\n\n```\n[c1]\n```\n\nThen [c1].'
    const citations = [cite('c1'), cite('c2')]
    const html = render(text, citations)

    // c2 is the first real use, so it is Source 1 and c1 (used later in prose) Source 2
    expect(chips(html)).toEqual([
      ['1', '1'],
      ['2', '2'],
    ])
    expect(html.match(/href="#source-m1-1"/g)).toHaveLength(1)
    expect(citationView(text, citations, 'm1').numbers).toEqual(new Map([['c2', 1], ['c1', 2]]))
  })

  it('numbers a source cited only inside code after the cited ones, as an uncited source', () => {
    const view = citationView('Only `[c1]` here, and [c2].', [cite('c1'), cite('c2')], 'm1')

    expect([...view.numbers!]).toEqual([['c2', 1]])
  })

  it('numbers by a plain scan while streaming, so a marker in code is counted until the answer completes', () => {
    const text = 'Write `[c1]` like so [c2].'
    const citations = [cite('c1'), cite('c2')]

    // parse: false is the streaming path: no markdown parse, so code is not seen
    expect(citationView(text, citations, 'm1', false).numbers).toEqual(new Map([['c1', 1], ['c2', 2]]))
    expect(citationView(text, citations, 'm1').numbers).toEqual(new Map([['c2', 1]]))
  })

  it('keeps the per-message rule and the sources map on the streaming path', () => {
    expect(citationView('Hi [c1].', [cite(null)], 'm1', false).numbers).toBeNull()
    const view = citationView('A [c9] B [c2].', [cite('c1'), cite('c2', 'Handbook', 'p. 2')], 'm1', false)

    expect([...view.numbers!]).toEqual([['c2', 1]]) // c9 is invented
    expect(view.sources).toEqual(new Map([[1, { title: 'Handbook', locator: 'p. 2' }]]))
  })
})
