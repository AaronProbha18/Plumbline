import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it } from 'vitest'
import { EmbeddingMismatchBanner } from './EmbeddingMismatchBanner'

const render = (indexed: string[], configured: string) =>
  renderToStaticMarkup(<EmbeddingMismatchBanner indexed={indexed} configured={configured} />)

it('names the indexed and configured models and both fixes, and says chat still works', () => {
  const html = render(['ollama:a'], 'ollama:b')

  expect(html).toContain('indexed with ollama:a')
  expect(html).toContain('ollama:b is configured')
  expect(html).toContain('switch the PLUMBLINE_EMBEDDINGS setting back')
  expect(html).toContain('delete the documents and upload them again')
  expect(html).toContain('keep chatting')
  expect(html).toContain('role="status"')
})

it('lists every indexed model of a mixed library', () => {
  expect(render(['a', 'b'], 'a')).toContain('indexed with a, b')
})

it('escapes model ids', () => {
  const html = render(['<script>x</script>'], 'b')

  expect(html).not.toContain('<script>')
  expect(html).toContain('&lt;script&gt;')
})
