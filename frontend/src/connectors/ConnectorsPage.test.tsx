/// <reference types="node" /> // the guard test checks docs/ on disk
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { DocumentSummary } from '../documents/api'
import type { Quality } from '../quality/api'
import type { Connector } from './api'
import { countByConnector } from '../documents/pageLogic'
import { ConnectorsView } from './ConnectorsPage'
import { DOCS_URL } from '@/lib/docsSite'

const connectors: Connector[] = [
  { name: 'docx', extensions: ['.docx'], contract_version: 1, builtin: true },
  { name: 'pdf', extensions: ['.pdf'], contract_version: 1, builtin: true },
]
const doc = (connector: string, i: number): DocumentSummary => ({
  document_id: `doc_${i}`,
  title: `T${i}`,
  connector,
  created_at: '2026-11-01T10:00:00Z',
  collections: [],
})
const documents = [doc('pdf', 1), doc('pdf', 2), doc('pdf', 3)]
const metrics = { correctness: 0.9, faithfulness: 0.88, abstention: 0.95 }
const measured: Quality = {
  state: 'measured',
  result: 'FAIL',
  run_at: '2026-11-25T09:00:00+00:00',
  models: { chat: 'fake:chat', embeddings: 'fake:embed', judge: 'fake:judge' },
  threshold: 0.3,
  config_matches: true,
  config_differences: [],
  connectors: {
    pdf: { result: 'PASS', failed: [], metrics },
    docx: { result: 'FAIL', failed: ['correctness'], metrics: { ...metrics, correctness: 0.7 } },
  },
}
const view = (over: Partial<Parameters<typeof ConnectorsView>[0]> = {}) =>
  renderToStaticMarkup(
    <ConnectorsView
      connectors={connectors}
      connectorsMessage=""
      quality={measured}
      qualityMessage=""
      documents={documents}
      {...over}
    />,
  )

describe('countByConnector', () => {
  it('counts documents per connector name', () => {
    expect(countByConnector(documents)).toEqual({ pdf: 3 })
    expect(countByConnector([])).toEqual({})
  })
})

describe('ConnectorsView', () => {
  it('shows a card per connector with its extensions and document count', () => {
    const html = view()

    expect(html.match(/<section aria-label="(PDF|DOCX)"/g)).toHaveLength(2)
    expect(html).toContain('Built-in · .pdf · 3 documents')
    expect(html).toContain('Built-in · .docx · 0 documents')
    expect(html.indexOf('DOCX')).toBeLessThan(html.indexOf('PDF'))
  })

  it('renders through PageHeader with exactly one h1', () => {
    const html = view()

    expect(html.match(/<h1/g)).toHaveLength(1)
    expect(html).toContain('border-b')
  })

  it('has the title, intro and the 0.80 explainer with its link, in every state', () => {
    for (const html of [view(), view({ connectors: null }), view({ connectorsMessage: "Couldn't load connectors." })]) {
      expect(html).toContain('>Connectors and quality</h1>')
      expect(html).toContain('A connector reads one file type and turns it into passages Plumbline can cite.')
      expect(html).toContain('The bar is 0.80 on correctness, faithfulness and abstention.')
      expect(html).toMatch(/<a href="https:\/\/plumbline-docs.netlify.app\/run\/eval-results\/"[^>]*>How it&#x27;s measured<\/a>/)
    }
  })

  it('shows the 0.80 explainer as plain text, with no left border or rule', () => {
    const html = view()
    const callout = html.match(/<p class="[^"]*">(?:(?!<\/p>).)*The bar is 0\.80(?:(?!<\/p>).)*<\/p>/)?.[0] ?? ''

    expect(callout).not.toBe('')
    expect(callout).not.toMatch(/border-[lsr]\b|border-[lsr]-|\bw-0\.5\b|<span aria-hidden="true" class="h-/)
  })

  it("opens How it's measured in a new tab on the eval results page", () => {
    const tag = view().match(/<a [^>]*href="https:\/\/plumbline-docs.netlify.app\/run\/eval-results\/"[^>]*>/)?.[0] ?? ''
    expect(tag).toContain('target="_blank"')
    expect(tag).toContain('rel="noreferrer"')
  })

  it('ends with Build your own, linking to the connector guide, once loaded', () => {
    for (const html of [view(), view({ connectors: [] })]) {
      expect(html).toContain('<section aria-label="Build your own"')
      expect(html).toContain('href="https://plumbline-docs.netlify.app/guides/connector-development-guide/"')
      expect(html).toContain('Connector guide')
    }
    expect(view().indexOf('Build your own')).toBeGreaterThan(view().indexOf('PDF'))
  })

  it('shows no planned connectors, and no card for a quality entry that is not loaded', () => {
    const html = view({ connectors: [connectors[1]] })

    expect(html).not.toMatch(/Planned|Coming next/)
    expect(html.match(/<section aria-label="(PDF|DOCX)"/g)).toHaveLength(1)
    expect(html).not.toContain('aria-label="DOCX"')
  })

  it('joins quality by connector name', () => {
    const html = view()

    expect(html).toContain('Passes')
    expect(html).toContain('Below bar')
    expect(html).toContain('0.70 (below 0.80)')
  })

  it('shows Not measured on every card when there is no valid run', () => {
    const html = view({ quality: { state: 'not_measured', eval_command: 'uv run plumbline-eval' } })

    expect(html.match(/Not measured/g)).toHaveLength(2)
    expect(html).not.toContain('Passes')
  })

  it('shows a loading line and no cards until both reads arrive', () => {
    for (const html of [view({ connectors: null }), view({ quality: null })]) {
      expect(html).toContain('Loading connectors…')
      expect(html).not.toContain('<section')
      expect(html).not.toContain('Build your own')
    }
  })

  it('shows the failure inline with Try again, and no cards, no loading line and no Build your own, when a read fails', () => {
    for (const over of [
      { connectorsMessage: "Couldn't load connectors." },
      { quality: null, qualityMessage: "Couldn't load quality." },
    ]) {
      const html = view({ ...over, onRetry: () => {} })
      expect(html).toContain((over.connectorsMessage ?? over.qualityMessage)!.replace("'", '&#x27;'))
      expect(html).toContain('>Try again</button>')
      expect(html).not.toContain('<section')
      expect(html).not.toContain('Build your own')
      expect(html).not.toContain('Loading')
    }
  })

  it('says so when no connectors are loaded', () => {
    expect(view({ connectors: [] })).toContain('No connectors loaded.')
  })
})

describe('docs links', () => {
  it('each docs-site link maps to an existing docs/<path>.md file', () => {
    const hrefs = [...view().matchAll(/href="([^"]+)"/g)].map((m) => m[1]).filter((h) => h.startsWith(DOCS_URL))
    expect(hrefs.length).toBeGreaterThan(0)
    for (const href of hrefs) {
      // ponytail: maps to docs/<path>.md only; add a <path>/index.md fallback if a page becomes a folder
      const page = href.slice(DOCS_URL.length).replace(/[#?].*$/, '').replace(/\/$/, '')
      const file = fileURLToPath(new URL(`../../../docs/${page}.md`, import.meta.url))
      expect(existsSync(file), `${href} -> docs/${page}.md`).toBe(true)
    }
  })
})
