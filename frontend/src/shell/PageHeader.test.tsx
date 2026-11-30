import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { PageBody, PageHeader } from './PageHeader'

describe('PageHeader', () => {
  it('renders one h1 in a bordered, padded bar', () => {
    const html = renderToStaticMarkup(<PageHeader title="Things" />)
    expect(html.match(/<h1/g)).toHaveLength(1)
    expect(html).toContain('Things')
    expect(html).toContain('border-b')
    expect(html).toContain('px-4')
    expect(html).toContain('md:px-10')
  })

  it('renders the description and action only when given', () => {
    const bare = renderToStaticMarkup(<PageHeader title="T" />)
    expect(bare).not.toContain('<p')
    expect(bare).not.toContain('<button')
    const full = renderToStaticMarkup(<PageHeader title="T" description="About it" action={<button>Go</button>} />)
    expect(full).toContain('About it')
    expect(full).toContain('<button>Go</button>')
  })
})

describe('PageBody', () => {
  it('applies the content padding', () => {
    const html = renderToStaticMarkup(<PageBody>x</PageBody>)
    expect(html).toContain('px-4 pt-6 pb-10 md:px-10')
  })
})
