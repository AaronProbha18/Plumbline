import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import App from './App'
import { ChatPane } from './chat/ChatPane'

vi.mock('./unanswered/useUnanswered', () => ({
  useUnanswered: () => ({ items: [], counts: { open: 250, dismissed: 0 }, message: '', refresh: () => {} }),
}))

describe('App accessible names', () => {
  it('names every chat control', () => {
    const html = renderToStaticMarkup(<ChatPane />)

    expect(html).toMatch(/<textarea[^>]*aria-label="Ask a question about your documents"/)
    expect(html).toMatch(/<button[^>]*aria-label="Send message"/)
  })

  it('shows a welcome on an empty thread, with no fixed prompts', () => {
    const html = renderToStaticMarkup(<ChatPane />)

    expect(html).toContain('Ask about your documents')
    expect(html).not.toContain('Summarise')
  })

  it('has no upload bar above the chat', () => {
    const html = renderToStaticMarkup(<ChatPane />)

    expect(html).not.toContain('Upload a PDF or Word document')
    expect(html).not.toContain('type="file"')
  })
})

describe('App sidebar count', () => {
  it('shows the true open count when items is shorter than counts.open', () => {
    expect(renderToStaticMarkup(<App />)).toContain('Unanswered (250)')
  })
})
