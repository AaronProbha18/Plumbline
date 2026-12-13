import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ChatHeader } from './ChatHeader'

const render = (title: string, documentCount: number) => renderToStaticMarkup(<ChatHeader title={title} documentCount={documentCount} />)

describe('ChatHeader', () => {
  it('shows the title as the heading', () => {
    expect(render('Refund window', 3)).toMatch(/<h1[^>]*>Refund window<\/h1>/)
  })

  it('says how many documents the chat searches', () => {
    expect(render('t', 3)).toContain('Searching all 3 documents')
    expect(render('t', 1)).toContain('Searching all 1 document<')
    expect(render('t', 0)).toContain('Searching all 0 documents')
  })

  it('names the scope instead of all documents', () => {
    const html = renderToStaticMarkup(<ChatHeader title="t" documentCount={3} scope={[{ id: 'col_1', name: 'HR Policies' }]} />)

    expect(html).toContain('Searching HR Policies')
    expect(html).not.toContain('Searching all')
  })

  it('escapes the title', () => {
    const html = render('<script>x</script>', 1)

    expect(html).not.toContain('<script>')
    expect(html).toContain('&lt;script&gt;')
  })

  it('is read-only: no control in it but the theme switch', () => {
    const withoutSwitch = render('t', 3).replace(/<button[^>]*role="switch".*?<\/button>/s, '')
    expect(withoutSwitch).not.toMatch(/<(button|input|select|textarea|a)\b/)
  })

  it('is one row at any width: title truncates, then scope control, then the switch, nothing wraps', () => {
    const html = renderToStaticMarkup(
      <ChatHeader title="A very long chat title that cannot fit at 360 px wide" documentCount={3}>
        <span>scope control</span>
      </ChatHeader>,
    )

    expect(html.indexOf('scope control')).toBeLessThan(html.indexOf('role="switch"'))
    expect(html.indexOf('<h1')).toBeLessThan(html.indexOf('scope control'))
    expect(html).not.toContain('flex-wrap') // no second row
    expect(html).not.toContain('w-full')
    expect(html).toContain('<div class="min-w-0 flex-1">') // the title takes the spare width
    expect(html).toMatch(/<h1 class="truncate /)
    expect(html).toContain('<div class="shrink-0"><span>scope control') // neither control shrinks or moves
  })
})
