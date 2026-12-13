/// <reference types="node" />
import { existsSync, readFileSync } from 'node:fs'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { ChatsProps } from '../conversations/ChatList'
import type { ModelStatus } from './health'
import type { Page } from './route'
import { Sidebar } from './Sidebar'

const chats: ChatsProps = {
  items: [
    { conversation_id: 'conv_A', title: 'Refund window', updated_at: '2026-11-02T10:00:00Z' },
    { conversation_id: 'conv_B', title: 'Pet policy', updated_at: '2026-11-01T10:00:00Z' },
  ],
  currentId: 'conv_A',
  onRename: () => {},
  onDelete: () => {},
}
const render = (page: Page = 'chat', collapsed = false, withChats?: ChatsProps, chatModel?: string | null, modelStatus?: ModelStatus) =>
  renderToStaticMarkup(
    <Sidebar
      page={page}
      documentCount={3}
      unansweredCount={4}
      collapsed={collapsed}
      onToggleCollapse={() => {}}
      onNewChat={() => {}}
      chats={withChats}
      chatModel={chatModel}
      modelStatus={modelStatus}
    />,
  )
const links = (html: string, href: string) => html.match(new RegExp(`<a[^>]*href="${href}"[^>]*>`, 'g')) ?? []

describe('Sidebar Docs link', () => {
  it('opens the docs site in a new tab', () => {
    const link = render().match(/<a[^>]*href="https:\/\/plumbline-docs\.netlify\.app\/"[^>]*>/)?.[0] ?? ''

    expect(link).toContain('target="_blank"')
    expect(link).toContain('rel="noreferrer"')
  })
})

describe('Sidebar Chats section', () => {
  it('is hidden when there are no chats, and when the sidebar is collapsed', () => {
    expect(render('chat', false, undefined)).not.toContain('Chats<')
    expect(render('chat', false, { ...chats, items: [] })).not.toContain('Chats<')
    expect(render('chat', true, chats)).not.toContain('Refund window')
  })

  it('sits between New chat and Knowledge, newest first, and marks the open chat', () => {
    const html = render('chat', false, chats)
    const at = ['New chat', '>Chats</h2>', 'Refund window', 'Pet policy', 'Knowledge'].map((t) => html.indexOf(t))

    expect(at.every((i) => i >= 0)).toBe(true)
    expect(at).toEqual([...at].sort((a, b) => a - b))
    expect(links(html, '/app/chats/conv_A')[0]).toContain('aria-current="page"')
    expect(links(html, '/app/chats/conv_B')[0]).not.toContain('aria-current')
  })

  it('does not take over the Documents or Connectors current-page marks', () => {
    const html = render('documents', false, { ...chats, currentId: undefined })

    expect(html.match(/aria-current="page"/g)).toHaveLength(1)
  })
})

describe('Sidebar', () => {
  it('lists logo, New chat, Knowledge and Docs in order', () => {
    const html = render()
    const order = ['Plumbline', 'New chat', 'Knowledge', 'Documents (3)', 'Unanswered (4)', 'Connectors and quality', 'Docs<']
    const at = order.map((t) => html.indexOf(t))

    expect(at.every((i) => i >= 0)).toBe(true)
    expect(at).toEqual([...at].sort((a, b) => a - b))
    expect(html).toContain('aria-label="Main"')
    expect(html).not.toContain('Coming soon')
    expect(html).not.toContain('Insights')
    expect(html).not.toContain('>Quality<')
  })

  it('marks Documents as the current page only on that page', () => {
    const link = (html: string) => html.match(/<a[^>]*href="\/app\/documents"[^>]*>/)?.[0] ?? ''

    expect(link(render('documents'))).toContain('aria-current="page"')
    expect(link(render('chat'))).not.toContain('aria-current')
  })

  it('makes Connectors and quality the one link to the page, current only there', () => {
    expect(links(render(), '/app/connectors')).toHaveLength(1)
    expect(render()).not.toContain('aria-disabled')
    expect(links(render('connectors'), '/app/connectors')[0]).toContain('aria-current="page"')
    expect(links(render('chat'), '/app/connectors')[0]).not.toContain('aria-current')
  })

  it('links Unanswered with its count, current only on that page', () => {
    expect(links(render(), '/app/unanswered')).toHaveLength(1)
    expect(render()).toContain('Unanswered (4)')
    expect(links(render('unanswered'), '/app/unanswered')[0]).toContain('aria-current="page"')
    expect(links(render('chat'), '/app/unanswered')[0]).not.toContain('aria-current')
  })

  it('links Settings at the bottom, above the model card and Docs, current only on that page', () => {
    const html = render('chat', false, undefined, 'fake:chat')
    const at = ['Connectors and quality', 'Settings', 'fake:chat', 'Docs<'].map((t) => html.indexOf(t))

    expect(at.every((i) => i >= 0)).toBe(true)
    expect(at).toEqual([...at].sort((a, b) => a - b))
    expect(links(html, '/app/settings')).toHaveLength(1)
    expect(links(render('settings'), '/app/settings')[0]).toContain('aria-current="page"')
    expect(links(render('chat'), '/app/settings')[0]).not.toContain('aria-current')
  })

  it('has no quality state in the sidebar', () => {
    expect(render()).not.toMatch(/Quality: |Passes|Below bar|Not measured/)
  })

  it('has no quality dialog any more', () => {
    expect(render()).not.toMatch(/aria-haspopup|data-slot="dialog/)
    for (const f of ['Quality.tsx', 'QualityPanel.tsx', 'label.ts'])
      expect(existsSync(new URL(`../quality/${f}`, import.meta.url))).toBe(false)
  })

  it('collapsed keeps every name as screen-reader text and offers Expand', () => {
    const html = render('chat', true)

    expect(html).toContain('aria-label="Expand sidebar"')
    expect(html).toContain('aria-expanded="false"')
    for (const name of ['Plumbline', 'New chat', 'Documents (3)', 'Unanswered (4)', 'Connectors and quality', 'Settings', 'Docs'])
      expect(html).toContain(`<span class="sr-only">${name}</span>`)
  })

  it('collapsed keeps the logo and reveals the expand button over it on hover or focus', () => {
    const html = render('chat', true)
    const button = html.match(/<button[^>]*aria-label="Expand sidebar"[^>]*>/)?.[0] ?? ''

    expect(html).toContain('<img src="/favicon.svg" alt="" class="size-7 shrink-0"')
    expect(button).toContain('opacity-0')
    expect(button).toContain('group-hover/head:opacity-100')
    expect(button).toContain('group-has-[:focus-visible]/head:opacity-100') // keyboard focus reveals it; mouse focus after a click must not
    expect(button).not.toContain('hidden')
  })

  it('expanded shows the collapse button with no hover trick', () => {
    expect(render('chat', false).match(/<button[^>]*aria-label="Collapse sidebar"[^>]*>/)?.[0]).not.toContain('opacity-0')
  })

  it('has tooltips on the icon-only items when collapsed, and on the collapse button in both states', () => {
    const triggers = (html: string) => html.match(/data-slot="tooltip-trigger"/g)?.length ?? 0

    expect(triggers(render('chat', true))).toBe(7) // expand, New chat, Documents, Unanswered, Connectors and quality, Settings, Docs
    expect(triggers(render('chat', false))).toBe(1) // collapse
  })

  it('expanded offers Collapse', () => {
    expect(render()).toContain('aria-label="Collapse sidebar"')
  })
})

describe('Sidebar chat model footer', () => {
  it('shows the model id above the Docs link', () => {
    const html = render('chat', false, undefined, 'fake:chat')

    expect(html).toContain('fake:chat')
    expect(html.indexOf('fake:chat')).toBeLessThan(html.indexOf('>Docs<'))
  })

  it('shows the checked status in words, with the reason in the tooltip and accessible name', () => {
    const show = (status: ModelStatus) => render('chat', false, undefined, 'fake:chat', status)

    expect(show({ status: 'checking', reason: null })).toContain('Checking')
    expect(show({ status: 'active', reason: null })).toContain('>Active<')
    const down = show({ status: 'unavailable', reason: 'Model server not reachable' })
    expect(down).toContain('Unavailable')
    expect(down).not.toContain('title=') // the reason is a tooltip on the status, not a native title
    expect(down.match(/data-slot="tooltip-trigger"/g)).toHaveLength(2) // the collapse button and the status
    expect(show({ status: 'active', reason: null }).match(/data-slot="tooltip-trigger"/g)).toHaveLength(1)
    expect(down).toContain('aria-label="Unavailable: Model server not reachable"')
  })

  it('starts as Checking and never says Configured', () => {
    expect(render('chat', false, undefined, 'fake:chat')).toContain('Checking')
    for (const status of ['checking', 'active', 'unavailable'] as const)
      expect(render('chat', false, undefined, 'fake:chat', { status, reason: null })).not.toContain('Configured')
    expect(render('chat', false, undefined, null)).not.toContain('Model')
  })

  it('shows nothing when there is no model, or the request failed', () => {
    for (const none of [null, undefined]) expect(render('chat', false, undefined, none)).not.toContain('text-xs text-muted-foreground">')
  })

  it('is hidden when the sidebar is collapsed', () => {
    expect(render('chat', true, undefined, 'fake:chat')).not.toContain('fake:chat')
  })
})

describe('Sidebar embedding model marker', () => {
  const withMarker = (collapsed: boolean, chatModel: string | null) =>
    renderToStaticMarkup(
      <Sidebar page="chat" documentCount={3} unansweredCount={4} collapsed={collapsed} onNewChat={() => {}} chatModel={chatModel} embeddingMismatch />,
    )

  it('shows the Embeddings mismatch marker in the model card, as a button', () => {
    const html = withMarker(false, 'ollama:m')

    expect(html).toContain('aria-label="Embedding model mismatch: show details"')
    expect(html).toContain('Embeddings don&#x27;t match')
  })

  it('still shows, by name, when the sidebar is collapsed or no model is shown', () => {
    expect(withMarker(true, 'ollama:m')).toContain('Embedding model mismatch: show details')
    expect(withMarker(false, null)).toContain('Embedding model mismatch: show details')
  })

  it('is absent without a mismatch', () => {
    expect(render('chat', false, undefined, 'ollama:m')).not.toContain('Embedding model mismatch')
  })
})

describe('Sidebar type sizes', () => {
  const read = (rel: string) => readFileSync(new URL(rel, import.meta.url), 'utf-8')
  const css = read('../index.css')
  // The type scale's smallest step (--text-caption), in px.
  const min = Number(/--text-caption:\s*([\d.]+)rem/.exec(css)?.[1]) * 16

  it('uses no arbitrary text size below the scale minimum in Sidebar.tsx and ChatList.tsx', () => {
    expect(min).toBe(12)
    for (const file of ['./Sidebar.tsx', '../conversations/ChatList.tsx']) {
      for (const m of read(file).matchAll(/text-\[([\d.]+)(px|rem)\]/g)) {
        expect(Number(m[1]) * (m[2] === 'rem' ? 16 : 1), `${file}: ${m[0]}`).toBeGreaterThanOrEqual(min)
      }
    }
  })

  it('sets the group labels and the Chats heading in the scale step, not text-xs', () => {
    const html = render('chat', false, chats)

    for (const label of ['Knowledge', 'Chats']) {
      expect(html).toMatch(new RegExp(`<(?:p|h2)[^>]*class="[^"]*\\btext-caption\\b[^"]*"[^>]*>${label}<`))
    }
  })
})
