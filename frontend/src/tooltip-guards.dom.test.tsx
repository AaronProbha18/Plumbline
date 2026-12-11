// @vitest-environment jsdom
// The "Guards" scenario of the app-shell spec's Tooltips requirement. Two rules, checked on the views below:
//   1. every icon-only <button> has a tooltip with the same words as its aria-label (or, for the kit's TooltipIconButton, its sr-only name);
//   2. no rendered element has a native `title` attribute.
// A new view with an icon-only button goes in `views`. A control a view cannot show (for example one that needs a running answer) is not covered.
import { act, cleanup, render } from '@testing-library/react'
import { useEffect } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TooltipProvider, WithTooltip } from '@/components/ui/tooltip'
import { ChatHeader } from './chat/ChatHeader'
import { ScopedChat } from './chat/ScopedChat'
import { RowMenu } from './collections/RowMenu'
import { ChatRowView } from './conversations/ChatList'
import { DocumentList } from './documents/DocumentList'
import { Sidebar } from './shell/Sidebar'
import { SidebarDrawer } from './shell/SidebarDrawer'
import { Toaster } from './toast/Toaster'
import { toasts } from './toast/useToast'

const noop = () => {}
const chat = { conversation_id: 'conv_A', title: 'Refund window', updated_at: '2026-11-02T10:00:00Z' }
const row = { chat, current: false, onStartRename: noop, onStartDelete: noop, onCancel: noop, onSave: noop, onConfirmDelete: noop }
const sidebar = (collapsed: boolean) => (
  <Sidebar
    page="chat"
    documentCount={1}
    unansweredCount={0}
    collapsed={collapsed}
    onToggleCollapse={noop}
    onNewChat={noop}
    chats={{ items: [chat], onRename: noop, onDelete: noop }}
    chatModel="fake:chat"
    modelStatus={{ status: 'unavailable', reason: 'Model server not reachable' }}
    embeddingMismatch
  />
)
const saved = {
  conversation_id: 'conv_A',
  title: 'Refund window',
  scope: null,
  turns: [{ answer_id: 'ans_1', question: 'What is the refund window?', answer: 'Thirty days.\n\n```\nrefund --all\n```', abstained: false, scope: null, citations: [] }],
}

/** The toast region with one warning in it. */
function ShownToast() {
  useEffect(() => void toasts.show({ variant: 'warning', key: 'guard', title: 'Your documents use a different embedding model' }), [])
  return <Toaster />
}

const views: [string, React.ReactNode][] = [
  ['the sidebar, expanded', sidebar(false)],
  ['the sidebar, collapsed', sidebar(true)],
  ['the menu button', <SidebarDrawer key="d" page="chat" documentCount={1} unansweredCount={0} onNewChat={noop} />],
  ['a chat row', <ChatRowView key="i" {...row} mode="idle" />],
  ['a chat row being renamed', <ChatRowView key="r" {...row} mode="rename" />],
  ['a document row', <DocumentList key="l" documents={[{ document_id: 'doc_A', title: 'Returns', connector: 'pdf', created_at: '2026-11-01T10:00:00Z', collections: [] }]} onDelete={noop} />],
  ['a collections menu', <RowMenu key="m" title="Returns" collections={[]} memberOf={[]} onToggle={noop} onNew={noop} />],
  ['a toast', <ShownToast key="t" />],
  ['the chat header', <ChatHeader key="h" title="Refund window" documentCount={1} />],
  ['a new chat', <ScopedChat key="n" title="t" documentCount={1} onConversation={noop} />],
  ['a saved chat with an answer', <ScopedChat key="s" title="t" documentCount={1} saved={saved} onConversation={noop} />],
]

beforeEach(() => {
  // jsdom has no ResizeObserver, which Base UI's positioning and the thread viewport need.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
  vi.stubGlobal('fetch', vi.fn(async (url: string) => (url.startsWith('/starter-questions') ? new Response('{"questions":[]}') : new Response('event: done\ndata: {}\n\n'))))
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

/** The text a sighted user sees in `el`: not `sr-only` text, not `aria-hidden` parts. */
const visibleText = (el: Element): string =>
  [...el.childNodes]
    .map((n) => (n.nodeType === Node.TEXT_NODE ? n.textContent : n instanceof Element && !n.classList.contains('sr-only') && n.getAttribute('aria-hidden') !== 'true' ? visibleText(n) : ''))
    .join('')
    .trim()
const srOnlyText = (el: Element) => [...el.querySelectorAll('.sr-only')].map((n) => n.textContent).join('').trim()
const popup = () => document.querySelector('[data-slot="tooltip-content"]')?.textContent ?? null

/** What is wrong with each icon-only button in the document, one line each; empty when all is well. */
function problems(): string[] {
  const found: string[] = []
  const buttons = [...document.querySelectorAll('button')].filter((b) => b.getAttribute('role') !== 'switch' && !visibleText(b)) // a switch's tooltip names the action: see ThemeToggle
  for (const button of buttons) {
    const name = button.getAttribute('aria-label') || srOnlyText(button)
    const where = `<button> ${JSON.stringify(name)} (${button.className.split(' ')[0]})`
    if (!name) {
      found.push(`${where} has no name`)
      continue
    }
    // A disabled button gets no focus: its tooltip is the reason, on the wrapper (DisabledReason) around it.
    const target = button.disabled ? button.closest<HTMLElement>('[role="group"][aria-label]') : button
    if (!target) {
      // The scroll-to-bottom button is disabled and invisible at the bottom of the thread, so there is nothing to hover and no reason to give.
      if (!button.className.includes('disabled:invisible')) found.push(`${where} is disabled and has no reason tooltip`)
      continue
    }
    act(() => target.focus())
    const shown = popup()
    act(() => target.blur())
    const expected = button.disabled ? target.getAttribute('aria-label') : name
    if (shown !== expected) found.push(`${where} shows ${JSON.stringify(shown)} on focus, not ${JSON.stringify(expected)}`)
  }
  return found
}

describe('guards', () => {
  it.each(views)('every icon-only button has a tooltip matching its name, and nothing has a title: %s', async (_, view) => {
    render(<TooltipProvider>{view}</TooltipProvider>)
    await vi.waitFor(() => expect(document.querySelector('button')).not.toBeNull()) // the thread renders after a tick
    expect(problems()).toEqual([])
    expect([...document.querySelectorAll('[title]')].map((el) => el.outerHTML.slice(0, 80))).toEqual([])
  })

  it('finds an icon-only button with no tooltip, and a native title', () => {
    render(
      <>
        <button type="button" aria-label="Bare">
          <svg aria-hidden="true" />
        </button>
        <span title="native" />
      </>,
    )

    expect(problems().map((p) => p.replace(/ \(.*?\)/, ''))).toEqual(['<button> "Bare" shows null on focus, not "Bare"'])
    expect(document.querySelectorAll('[title]')).toHaveLength(1)
  })

  it('finds an icon-only button whose tooltip says something other than its name', () => {
    render(
      <TooltipProvider>
        <WithTooltip label="Other">
          <button type="button" aria-label="Mine">
            <svg aria-hidden="true" />
          </button>
        </WithTooltip>
      </TooltipProvider>,
    )

    expect(problems().map((p) => p.replace(/ \(.*?\)/, ''))).toEqual(['<button> "Mine" shows "Other" on focus, not "Mine"'])
  })
})
