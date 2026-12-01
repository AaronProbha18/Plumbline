import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { loadCollections, useCollections } from './useCollections'

afterEach(() => vi.unstubAllGlobals())

describe('loadCollections', () => {
  it('returns the collections and no message on 200', async () => {
    const list = [{ id: 'col_A', name: 'HR', document_count: 1 }]
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(list), { status: 200 })))
    expect(await loadCollections()).toEqual({ collections: list, message: '' })
  })

  it('returns null and the message on a 500 or a network error', async () => {
    const failed = { collections: null, message: "Couldn't load collections. Try again." }
    vi.stubGlobal('fetch', vi.fn(async () => new Response(null, { status: 500 })))
    expect(await loadCollections()).toEqual(failed)
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
    expect(await loadCollections()).toEqual(failed)
  })
})

describe('useCollections', () => {
  it('is not loaded on the first render', () => {
    function Probe() {
      return <span>{String(useCollections().loaded)}</span>
    }
    expect(renderToStaticMarkup(<Probe />)).toBe('<span>false</span>')
  })
})
