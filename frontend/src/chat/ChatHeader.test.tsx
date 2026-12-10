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

  it('puts the theme switch last, after the scope control, and keeps it on the first row', () => {
    const html = renderToStaticMarkup(
      <ChatHeader title="t" documentCount={3}>
        <span>scope control</span>
      </ChatHeader>,
    )

    expect(html.indexOf('scope control')).toBeLessThan(html.indexOf('role="switch"'))
    expect(html).toContain('<div class="min-w-0 flex-1">') // the title never decides the wrap
    expect(html).toContain('<div class="order-2 shrink-0 sm:order-3">') // the switch is its own non-shrinking item
    expect(html).toContain('<div class="order-3 w-full sm:order-2 sm:w-auto"><span>scope control') // the scope control wraps, not the switch
  })
})
