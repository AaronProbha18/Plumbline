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
    expect(bare).not.toMatch(/<p[\s>]/) // not <path of an icon
    expect(bare.replace(/<button[^>]*role="switch".*?<\/button>/s, '')).not.toContain('<button')
    const full = renderToStaticMarkup(<PageHeader title="T" description="About it" action={<button>Go</button>} />)
    expect(full).toContain('About it')
    expect(full).toContain('<button>Go</button>')
  })
})

describe('PageHeader theme switch', () => {
  it('sits after the action, and keeps to the first row beside the title', () => {
    const html = renderToStaticMarkup(<PageHeader title="T" action={<button>Go</button>} />)

    expect(html.indexOf('<button>Go</button>')).toBeLessThan(html.indexOf('role="switch"'))
    expect(html).toContain('<div class="min-w-60 flex-1">') // the title never decides the wrap
    expect(html).toContain('<div class="order-2 shrink-0 sm:order-3">')
    expect(html).toContain('<div class="order-3 w-full sm:order-2 sm:w-auto"><button>Go</button>') // the action wraps, not the switch
  })
})

describe('PageHeader with an action, below sm', () => {
  it('keeps its second row: the header wraps and the action takes a full row', () => {
    const html = renderToStaticMarkup(<PageHeader title="T" action={<button>Go</button>} />)

    expect(html).toContain('flex-wrap')
    expect(html).toContain('order-3 w-full sm:order-2 sm:w-auto')
  })
})

describe('PageBody', () => {
  it('applies the content padding', () => {
    const html = renderToStaticMarkup(<PageBody>x</PageBody>)
    expect(html).toContain('px-4 pt-6 pb-10 md:px-10')
  })
})
