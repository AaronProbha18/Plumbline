import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it } from 'vitest'
import { EmbeddingMismatchToast } from './EmbeddingMismatchToast'

const render = (indexed: string[], configured: string) =>
  renderToStaticMarkup(<EmbeddingMismatchToast indexed={indexed} configured={configured} onDismiss={() => {}} />)

it('names the indexed and configured models and both fixes, and says chat still works', () => {
  const html = render(['ollama:a'], 'ollama:b')

  expect(html).toContain('Indexed with')
  expect(html).toContain('>ollama:a</code>')
  expect(html).toContain('Configured now')
  expect(html).toContain('>ollama:b</code>')
  expect(html).toContain('PLUMBLINE_EMBEDDINGS</code>')
  expect(html).toContain('back to the indexed model and restart')
  expect(html).toContain('delete the documents and upload them again')
  expect(html).toContain('keep chatting')
  expect(html).toContain('href="/app/documents"')
  expect(html).toContain('/run/troubleshooting/#embedding-model-mismatch')
  expect(html).toContain('role="status"')
  expect(html).toContain('aria-label="Dismiss"')
})

it('lists every indexed model of a mixed library', () => {
  const html = render(['a', 'b'], 'a')

  expect(html).toContain('>a</code>')
  expect(html).toContain('>b</code>')
})

it('hints that x and x:latest may be one model, only when the ids differ that way', () => {
  expect(render(['ollama:m'], 'ollama:m:latest')).toContain('written two ways')
  expect(render(['ollama:m'], 'ollama:other')).not.toContain('written two ways')
})

it('escapes model ids', () => {
  const html = render(['<script>x</script>'], 'b')

  expect(html).not.toContain('<script>')
  expect(html).toContain('&lt;script&gt;')
})
