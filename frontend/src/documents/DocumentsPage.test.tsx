import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { UploadOutcome } from '../upload/api'
import type { DocumentSummary } from './api'
import { DocumentsPage } from './DocumentsPage'
import { description, filterBySelection, filterDocuments, uploadAndRefresh } from './pageLogic'

afterEach(() => vi.unstubAllGlobals())

const alpha: DocumentSummary = { document_id: 'doc_1', title: 'Alpha', connector: 'pdf', created_at: '2026-01-02T00:00:00Z', collections: [] }
const beta: DocumentSummary = { document_id: 'doc_2', title: 'Beta', connector: 'docx', created_at: '2026-01-01T00:00:00Z', collections: [] }
const noop = async () => {}

describe('filterDocuments', () => {
  it('searches the title in any case', () => {
    expect(filterDocuments([alpha, beta], 'ALP', 'all')).toEqual([alpha])
  })

  it('filters by type', () => {
    expect(filterDocuments([alpha, beta], '', 'docx')).toEqual([beta])
    expect(filterDocuments([alpha, beta], '', 'pdf')).toEqual([alpha])
    expect(filterDocuments([alpha, beta], 'beta', 'pdf')).toEqual([])
  })

  it('keeps the given order with no query and all types', () => {
    expect(filterDocuments([alpha, beta], '', 'all')).toEqual([alpha, beta])
  })
})

describe('filterBySelection', () => {
  const hr = { id: 'col_hr', name: 'HR' }
  const filed = { ...alpha, collections: [hr] }

  it('returns everything for all', () => {
    expect(filterBySelection([filed, beta], 'all')).toEqual([filed, beta])
  })

  it('returns only the documents in the collection', () => {
    expect(filterBySelection([filed, beta], 'col_hr')).toEqual([filed])
    expect(filterBySelection([filed, beta], 'col_other')).toEqual([])
  })

  it('returns only documents in no collection for unsorted', () => {
    expect(filterBySelection([filed, beta], 'unsorted')).toEqual([beta])
  })
})

describe('DocumentsPage', () => {
  const render = (documents: DocumentSummary[]) =>
    renderToStaticMarkup(<DocumentsPage documents={documents} message="" refresh={() => {}} remove={noop} />)

  it('renders through PageHeader with one h1 and the count description', () => {
    const html = render([alpha, beta])

    expect(html.match(/<h1/g)).toHaveLength(1)
    expect(html).toContain('border-b')
    expect(html).toContain('2 documents. Plumbline answers only from these.')
    expect(render([alpha])).toContain('1 document. Plumbline')
  })

  it('has a named Upload button in the header and says how many collections there are', () => {
    expect(render([alpha])).toMatch(/<button[^>]*>.*Upload<\/button>/)
    expect(description(6, 4)).toBe('6 documents in 4 collections. A document can be in several collections.')
    expect(description(1, 1)).toBe('1 document in 1 collection. A document can be in several collections.')
  })

  it('renders the collections panel with All documents and Unsorted', () => {
    const html = render([alpha, beta])

    expect(html).toContain('aria-label="Collections"')
    expect(html).toMatch(/aria-current="true"[^>]*>.*All documents.*<span class="[^"]*">2<\/span>/)
    expect(html).toContain('Unsorted')
    expect(html).toContain('Showing All documents')
  })

  it('lists documents newest first with type and delete buttons', () => {
    const html = render([alpha, beta])

    expect(html.indexOf('Alpha')).toBeLessThan(html.indexOf('Beta'))
    expect(html).toContain('PDF')
    expect(html).toContain('DOCX')
    expect(html).toContain('aria-label="Delete Alpha"')
  })

  it('shows the empty state that points to upload', () => {
    expect(render([])).toContain('No documents yet. Upload a PDF or DOCX to get started.')
  })

  it('has one upload entry: the header button, a compact drop strip, and a single hidden file input', () => {
    const html = render([alpha])

    expect(html.match(/type="file"/g)).toHaveLength(1)
    expect(html.match(/<input\b[^>]*type="file"[^>]*>/)![0]).toMatch(/tabindex="-1"[^>]*class="hidden"|class="hidden"[^>]*tabindex="-1"/)
    expect(html).not.toContain('Browse files')
    expect(html).toMatch(/<div[^>]*border-dashed[^>]*>.*Drop a PDF or Word document here, or use Upload\./)
    expect(html).toMatch(/<button[^>]*>.*Upload<\/button>/) // a native button: keyboard reachable, with the shared focus ring
  })

  it('names every control and has a status region', () => {
    const html = render([alpha])

    expect(html).toMatch(/<input[^>]*aria-label="Upload a PDF or Word document"[^>]*type="file" accept="\.pdf,\.docx"/)
    expect(html).toMatch(/Search<\/span>[\s\S]*<input[^>]*type="search"/)
    expect(html).toContain('role="group" aria-label="Filter by type"')
    expect(html).toMatch(/aria-pressed="true"[^>]*>All(<!-- --> )? ?(<!-- -->)?1</)
    expect(html).toContain('role="status"')
    expect(html).toContain('aria-live="polite"')
  })
})

describe('uploadAndRefresh', () => {
  const file = new File(['x'], 'a.pdf')
  const outcome = (kind: UploadOutcome['kind']): UploadOutcome => ({ kind, message: kind })

  it('refreshes once for a newly indexed file and returns the outcome', async () => {
    const refresh = vi.fn()
    expect(await uploadAndRefresh(file, refresh, async () => outcome('indexed'))).toEqual(outcome('indexed'))
    expect(refresh).toHaveBeenCalledTimes(1)
  })

  it.each(['already-indexed', 'unsupported', 'unreadable', 'error'] as const)('does not refresh for %s', async (kind) => {
    const refresh = vi.fn()
    await uploadAndRefresh(file, refresh, async () => outcome(kind))
    expect(refresh).not.toHaveBeenCalled()
  })

  it('passes the collection to the upload and refreshes for an already-indexed file that joined it', async () => {
    const refresh = vi.fn()
    const upload = vi.fn(async () => outcome('already-indexed'))

    await uploadAndRefresh(file, refresh, upload, 'col_A')

    expect(upload).toHaveBeenCalledWith(file, 'col_A')
    expect(refresh).toHaveBeenCalledTimes(1)
  })

  it('does not refresh for an already-indexed file when no collection was given', async () => {
    const refresh = vi.fn()
    await uploadAndRefresh(file, refresh, async () => outcome('already-indexed'), undefined)
    expect(refresh).not.toHaveBeenCalled()
  })

  it('refreshes after a real 201 through fetch', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Response.json({ title: 'A', chunks: 3 }, { status: 201 })))
    const refresh = vi.fn()
    const result = await uploadAndRefresh(file, refresh)
    expect(result.kind).toBe('indexed')
    expect(refresh).toHaveBeenCalledTimes(1)
  })
})
