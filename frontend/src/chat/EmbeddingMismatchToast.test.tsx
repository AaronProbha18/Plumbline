import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it } from 'vitest'
import { EmbeddingMismatchToast } from './EmbeddingMismatchToast'

const render = (indexed: string[], configured: string) =>
  renderToStaticMarkup(<EmbeddingMismatchToast indexed={indexed} configured={configured} onDismiss={() => {}} />)

it('names the indexed and configured models, the docs link and Details, and offers Dismiss', () => {
  const html = render(['ollama:a'], 'ollama:b')

  expect(html).toContain('>ollama:a</code>')
  expect(html).toContain('>ollama:b</code>')
  expect(html).toContain('/run/troubleshooting/#embedding-model-mismatch')
  expect(html).toContain('>Details</button>')
  expect(html).toContain('aria-label="Dismiss"')
  expect(html).toContain('role="status"')
})

it('lists every indexed model of a mixed library', () => {
  const html = render(['a', 'b'], 'a')

  expect(html).toContain('>a</code>')
  expect(html).toContain('>b</code>')
})



it('escapes model ids', () => {
  const html = render(['<script>x</script>'], 'b')

  expect(html).not.toContain('<script>')
  expect(html).toContain('&lt;script&gt;')
})

it('is full width above the composer on phones and a 400px panel from sm up', () => {
  const html = render(['ollama:a'], 'ollama:b')

  expect(html).toContain('max-sm:inset-x-3')
  expect(html).toContain('max-sm:w-auto')
  expect(html).toContain('w-[400px]')
})
