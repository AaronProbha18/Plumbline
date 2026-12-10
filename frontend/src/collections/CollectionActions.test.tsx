import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { CollectionActions } from './CollectionActions'

const hr = { id: 'col_hr', name: 'HR Policies', document_count: 2 }
const render = (current: typeof hr | null) => renderToStaticMarkup(<CollectionActions current={current} onChanged={() => {}} />)
const button = (html: string, name: string) => html.match(new RegExp(`<button[^>]*aria-label="${name}"[^>]*>`))?.[0] ?? ''

describe('CollectionActions', () => {
  it('shows Rename and Delete as bordered and danger buttons for a real collection', () => {
    const html = render(hr)
    const rename = button(html, 'Rename HR Policies')
    const del = button(html, 'Delete HR Policies')

    expect(rename).toMatch(/type="button"/)
    expect(rename).toContain('border-border') // outline: a visible edge, like New collection
    expect(del).toMatch(/type="button"/)
    expect(del).toContain('bg-destructive-muted') // danger style: a filled surface, not plain text
    expect(del).toContain('text-destructive')
    expect(del).not.toContain('hover:bg-muted') // not the ghost style
  })

  it('offers neither for All documents or Unsorted', () => {
    const html = render(null)

    expect(html).toContain('New collection')
    expect(html).not.toContain('Rename')
    expect(html).not.toContain('Delete')
  })
})
