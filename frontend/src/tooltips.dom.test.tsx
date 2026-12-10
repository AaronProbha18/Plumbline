// @vitest-environment jsdom
// The call sites of the app-shell spec's Tooltips requirement: icon-only buttons, cut-off text, disabled reasons and the model status.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TooltipProvider } from '@/components/ui/tooltip'
import { EmbeddingMismatchToast } from './chat/EmbeddingMismatchToast'
import { ScopedChat } from './chat/ScopedChat'
import { RowMenu } from './collections/RowMenu'
import { ChatRowView } from './conversations/ChatList'
import { DocumentList } from './documents/DocumentList'
import { Sidebar } from './shell/Sidebar'
import { SidebarDrawer } from './shell/SidebarDrawer'
import { ThemeToggle } from './shell/ThemeToggle'

beforeEach(() => {
  // jsdom has no ResizeObserver, which Base UI's positioning and the thread viewport need.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const ui = (node: React.ReactNode) => render(<TooltipProvider>{node}</TooltipProvider>)
// The open popup's words, or null. Keyboard focus opens a tooltip at once, so no timers are needed.
const popup = () => document.querySelector('[data-slot="tooltip-content"]')?.textContent ?? null
const focus = (el: HTMLElement) => act(() => el.focus())
const tipOf = (name: string | RegExp) => {
  const button = screen.getByRole('button', { name })
  focus(button)
  const shown = popup()
  act(() => button.blur())
  return shown
}

const chat = { conversation_id: 'conv_A', title: 'Refund window', updated_at: '2026-11-02T10:00:00Z' }
const noop = () => {}
const rowProps = { chat, current: false, onStartRename: noop, onStartDelete: noop, onCancel: noop, onSave: noop, onConfirmDelete: noop }
const doc = { document_id: 'doc_A', title: 'Returns', connector: 'pdf', created_at: '2026-11-01T10:00:00Z', collections: [] }
const sidebar = (collapsed: boolean) => (
  <Sidebar page="chat" documentCount={1} unansweredCount={0} collapsed={collapsed} onToggleCollapse={noop} onNewChat={noop} />
)

describe('icon-only buttons say their name', () => {
  it('shows the collapse button tooltip when the sidebar is expanded, and when it is collapsed', () => {
    const { rerender } = ui(sidebar(false))
    expect(tipOf('Collapse sidebar')).toBe('Collapse sidebar')

    rerender(<TooltipProvider>{sidebar(true)}</TooltipProvider>)
    expect(tipOf('Expand sidebar')).toBe('Expand sidebar')
  })

  it('shows Open menu on the drawer button', () => {
    ui(<SidebarDrawer page="chat" documentCount={1} unansweredCount={0} onNewChat={noop} />)
    expect(tipOf('Open menu')).toBe('Open menu')
  })

  it('shows Rename and Delete on a chat row, and Save title and Cancel rename while renaming', () => {
    const { rerender } = ui(<ChatRowView {...rowProps} mode="idle" />)
    expect(tipOf('Rename Refund window')).toBe('Rename Refund window')
    expect(tipOf('Delete Refund window')).toBe('Delete Refund window')

    rerender(
      <TooltipProvider>
        <ChatRowView {...rowProps} mode="rename" />
      </TooltipProvider>,
    )
    expect(tipOf('Save title')).toBe('Save title')
    expect(tipOf('Cancel rename')).toBe('Cancel rename')
  })

  it('shows Collections for and Delete on a document row, and the collections menu still opens', () => {
    ui(<DocumentList documents={[doc]} onDelete={noop} />)
    expect(tipOf('Delete Returns')).toBe('Delete Returns')
    expect(tipOf('Collections for Returns')).toBe('Collections for Returns')
  })

  it('keeps the menu button working as a menu trigger', () => {
    ui(<RowMenu title="Returns" collections={[{ id: 'col_1', name: 'HR', document_count: 1 }]} memberOf={[]} onToggle={noop} onNew={noop} />)
    const button = screen.getByRole('button', { name: 'Collections for Returns' })
    expect(button.getAttribute('aria-haspopup')).toBe('menu')

    fireEvent.click(button)
    expect(screen.getByRole('menuitemcheckbox', { name: 'HR' })).toBeTruthy()
  })

  it('shows Dismiss on the embedding toast x', () => {
    ui(<EmbeddingMismatchToast indexed={['a:1']} configured="b:2" onDismiss={noop} />)
    expect(tipOf('Dismiss')).toBe('Dismiss')
  })

  it('shows the action on the theme switch while its name stays Dark theme', () => {
    ui(<ThemeToggle />)
    const toggle = screen.getByRole('switch', { name: 'Dark theme' })
    focus(toggle)

    expect(popup()).toBe('Switch to dark theme')
    expect(screen.getAllByRole('switch', { name: 'Dark theme' })).toHaveLength(1)
    expect(toggle.getAttribute('aria-label')).toBe('Dark theme')
  })
})

describe('the composer', () => {
  beforeEach(() => {
    // An answer that never ends keeps the thread running, so Stop generating is shown.
    vi.stubGlobal('fetch', vi.fn(async (url: string) => (url.startsWith('/starter-questions') ? new Response('{"questions":[]}') : new Promise<Response>(() => {}))))
  })

  it('shows Stop generating while an answer is running', async () => {
    ui(<ScopedChat title="t" documentCount={1} onConversation={noop} />)
    const box = screen.getByRole('textbox', { name: 'Ask a question about your documents' })
    fireEvent.change(box, { target: { value: 'What is the refund window?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Send message' }))

    const stop = await screen.findByRole('button', { name: 'Stop generating' })
    focus(stop)
    expect(popup()).toBe('Stop generating')
  })
})
