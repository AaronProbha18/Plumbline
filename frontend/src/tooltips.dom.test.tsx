// @vitest-environment jsdom
// The call sites of the app-shell spec's Tooltips requirement: icon-only buttons, cut-off text, disabled reasons and the model status.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TooltipProvider } from '@/components/ui/tooltip'
import { ChatPane } from './chat/ChatPane'
import { ChatHeader } from './chat/ChatHeader'
import { ScopedChat } from './chat/ScopedChat'
import { RowMenu } from './collections/RowMenu'
import { ChatRowView } from './conversations/ChatList'
import { DocumentList } from './documents/DocumentList'
import { UnansweredView } from './unanswered/UnansweredPage'
import { Sidebar } from './shell/Sidebar'
import { SidebarDrawer } from './shell/SidebarDrawer'
import { ThemeToggle } from './shell/ThemeToggle'
import { Toaster } from './toast/Toaster'
import { toasts } from './toast/useToast'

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

// A mouse resting on the element for longer than the delay.
const hoverFor500 = (el: HTMLElement) => {
  vi.useFakeTimers()
  act(() => {
    fireEvent.pointerEnter(el, { pointerType: 'mouse' })
    fireEvent.mouseEnter(el)
    fireEvent.pointerMove(el, { pointerType: 'mouse' })
    fireEvent.mouseMove(el)
  })
  act(() => void vi.advanceTimersByTime(500))
  vi.useRealTimers()
  return popup()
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

  it('shows Dismiss on the toast x', () => {
    ui(<Toaster />)
    act(() => void toasts.show({ variant: 'warning', key: 'tip', title: 'Your documents use a different embedding model' }))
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

describe('cut-off text', () => {
  const FULL = 'A chat title that is much too long to fit in the sidebar'
  beforeEach(() => {
    // jsdom does no layout: say that text needs 10 px a character in a 100 px box, and load the clipping the classes give.
    Object.defineProperty(HTMLElement.prototype, 'scrollWidth', { configurable: true, get(this: HTMLElement) { return this.textContent.length * 10 } })
    Object.defineProperty(HTMLElement.prototype, 'clientWidth', { configurable: true, get: () => 100 })
    document.head.insertAdjacentHTML('beforeend', '<style id="clip">.truncate, .line-clamp-2 { overflow: hidden }</style>')
  })
  afterEach(() => {
    // @ts-expect-error: drop the own property so jsdom's inherited getter is back
    delete HTMLElement.prototype.scrollWidth
    // @ts-expect-error: as above
    delete HTMLElement.prototype.clientWidth
    document.getElementById('clip')?.remove()
  })

  const row = (title: string) => <ChatRowView {...rowProps} chat={{ ...chat, title }} mode="idle" />

  it('shows a cut-off chat title in full on hover and on keyboard focus, and none when it fits', () => {
    ui(row(FULL))
    const link = screen.getByRole('link', { name: FULL })

    expect(hoverFor500(link)).toBe(FULL)
    act(() => fireEvent.mouseLeave(link))
    focus(link)
    expect(popup()).toBe(FULL)

    cleanup() // the long title's tooltip is still open; start again with the short one
    ui(row('Pets'))
    const fits = screen.getByRole('link', { name: 'Pets' })
    expect(hoverFor500(fits)).toBeNull()
    focus(fits)
    expect(popup()).toBeNull()
  })

  it('shows the chat header title in full only when it is cut off', () => {
    ui(<ChatHeader title={FULL} documentCount={1} />)
    expect(hoverFor500(screen.getByRole('heading', { name: FULL }))).toBe(FULL)

    cleanup()
    ui(<ChatHeader title="Pets" documentCount={1} />)
    expect(hoverFor500(screen.getByRole('heading', { name: 'Pets' }))).toBeNull()
  })

  describe('starter questions', () => {
    const LONG_Q = 'A starter question that is far too long to fit on two lines of the list'
    const LONG_SOURCE = 'A document with a very long title.pdf'
    let questions: object[]
    beforeEach(() => {
      vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string) =>
          url.startsWith('/starter-questions') ? new Response(JSON.stringify({ questions })) : new Response('event: done\ndata: {}\n\n'),
        ),
      )
    })
    const open = async () => {
      ui(<ChatPane hasDocuments />)
      return screen.findByRole('button', { name: /^Ask: / })
    }

    it('shows a cut-off question and a cut-off source in full, with no native title', async () => {
      questions = [{ question: LONG_Q, document_id: 'doc_1', document_title: LONG_SOURCE }]
      const button = await open()

      expect(hoverFor500(button.querySelector('.aui-thread-welcome-suggestion-text-1')!)).toBe(LONG_Q)
      act(() => fireEvent.mouseLeave(button.querySelector('.aui-thread-welcome-suggestion-text-1')!))
      expect(hoverFor500(button.querySelector('.aui-thread-welcome-suggestion-text-2')!)).toBe(LONG_SOURCE)
      expect(document.querySelector('[title]')).toBeNull()
    })

    it('shows nothing for a question and source that fit', async () => {
      questions = [{ question: 'Short?', document_id: 'doc_1', document_title: 'Returns' }]
      const button = await open()

      expect(hoverFor500(button.querySelector('.aui-thread-welcome-suggestion-text-1')!)).toBeNull()
      expect(hoverFor500(button.querySelector('.aui-thread-welcome-suggestion-text-2')!)).toBeNull()
    })
  })
})

describe('disabled controls say why', () => {
  const item = { id: 'uq_1', dismissal_reason: null, question: 'What is the refund window?', count: 3, last_asked_at: '2026-11-20T10:00:00Z', reason: 'not_in_documents', feedback_reason: null, dismissed_at: null, count_since_dismissed: 0, may_be_answered: false } as const
  const view = (props: { items: (typeof item)[]; running?: boolean }) => (
    <UnansweredView
      {...props}
      counts={{ open: props.items.length, dismissed: 0 }}

      days={30}
      onDays={noop}
      onDismiss={noop}
      dismissed={false}
      onDismissed={noop}
      onRestore={noop}
      onRecheck={noop}
    />
  )

  it('Re-check all says "No open questions" on hover and on focus, while the button stays disabled', () => {
    ui(view({ items: [] }))
    const wrapper = screen.getByRole('group', { name: 'No open questions' })
    expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(true)

    expect(hoverFor500(wrapper)).toBe('No open questions')
    act(() => fireEvent.mouseLeave(wrapper))
    cleanup()
    ui(view({ items: [] }))
    focus(screen.getByRole('group', { name: 'No open questions' }))
    expect(popup()).toBe('No open questions')
  })

  it('Re-check all says "A re-check is already running" while one runs', () => {
    ui(view({ items: [item], running: true }))
    expect(hoverFor500(screen.getByRole('group', { name: 'A re-check is already running' }))).toBe('A re-check is already running')
  })

  it('Re-check all has no wrapper and no reason when it can run', () => {
    ui(view({ items: [item] }))
    expect(screen.queryByRole('group', { name: /re-check|open questions/i })).toBeNull()
    expect((screen.getByRole('button', { name: 'Re-check all' }) as HTMLButtonElement).disabled).toBe(false)
  })

  describe('Send', () => {
    beforeEach(() => {
      vi.stubGlobal('fetch', vi.fn(async (url: string) => (url.startsWith('/starter-questions') ? new Response('{"questions":[]}') : new Response('event: done\ndata: {}\n\n'))))
    })

    it('says "Type a question to send" on hover and on focus of its wrapper, and nothing once there is a question', () => {
      ui(<ScopedChat title="t" documentCount={1} onConversation={noop} />)
      const send = screen.getByRole('button', { name: 'Send message' }) as HTMLButtonElement
      expect(send.disabled).toBe(true)
      const wrapper = screen.getByRole('group', { name: 'Type a question to send' })

      expect(hoverFor500(wrapper)).toBe('Type a question to send')
      act(() => fireEvent.mouseLeave(wrapper))
      focus(wrapper)
      expect(popup()).toBe('Type a question to send')
      act(() => wrapper.blur())

      fireEvent.change(screen.getByRole('textbox', { name: 'Ask a question about your documents' }), { target: { value: 'What is the refund window?' } })
      expect(screen.queryByRole('group', { name: 'Type a question to send' })).toBeNull()
      expect((screen.getByRole('button', { name: 'Send message' }) as HTMLButtonElement).disabled).toBe(false)
    })
  })
})

describe('model status', () => {
  const card = (reason: string | null) => (
    <Sidebar page="chat" documentCount={1} unansweredCount={0} collapsed={false} onNewChat={noop} chatModel="fake:chat" modelStatus={{ status: 'unavailable', reason }} />
  )

  it('shows its reason in a tooltip on hover and on focus, and no native title', () => {
    ui(card('Model server not reachable'))
    const status = screen.getByRole('status', { name: 'Unavailable: Model server not reachable' })

    expect(hoverFor500(status)).toBe('Model server not reachable')
    act(() => fireEvent.mouseLeave(status))
    cleanup()
    ui(card('Model server not reachable'))
    focus(screen.getByRole('status', { name: 'Unavailable: Model server not reachable' }))
    expect(popup()).toBe('Model server not reachable')
    expect(document.querySelector('[title]')).toBeNull()
  })

  it('has no tooltip and no tab stop without a reason', () => {
    ui(card(null))
    const status = screen.getByRole('status', { name: 'Unavailable' })

    expect(status.hasAttribute('tabindex')).toBe(false)
    expect(hoverFor500(status)).toBeNull()
  })
})
