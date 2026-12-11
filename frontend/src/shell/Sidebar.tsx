import {
  BookOpenIcon,
  ChevronRightIcon,
  CircleHelpIcon,
  FileTextIcon,
  MessageSquarePlusIcon,
  PanelLeftCloseIcon,
  PanelLeftOpenIcon,
  PlugIcon,
  SettingsIcon,
  TriangleAlertIcon,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ChatList, type ChatsProps } from '../conversations/ChatList'
import { WithTooltip } from '@/components/ui/tooltip'
import { DOCS_URL } from '@/lib/docsSite'
import type { ModelStatus } from './health'
import { isPlainClick, navigate, type Page } from './route'

const item =
  'flex min-h-9 items-center gap-2.5 rounded-lg px-2.5 text-sm outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring'

type Props = {
  page: Page
  documentCount: number
  unansweredCount: number // groups in the last 30 days
  collapsed: boolean
  onToggleCollapse?: () => void // omitted in the drawer, where collapsing means nothing
  onNewChat: () => void
  onNavigate?: () => void // after a navigating click, so the drawer can close
  chats?: ChatsProps // the saved chats; the section is hidden when there are none or the sidebar is collapsed
  chatModel?: string | null // the running chat model, shown above Docs; nothing when absent or collapsed
  modelStatus?: ModelStatus // its checked status; Checking when omitted
  embeddingMismatch?: boolean // the documents' embedding model is not the configured one: a marker that stays while it is so
  onShowEmbeddingMismatch?: () => void // the marker's click: reopen the toast
}

const statusText = { checking: 'Checking', active: 'Active', unavailable: 'Unavailable' } as const
const statusColor = { checking: 'text-muted-foreground', active: 'text-success', unavailable: 'text-destructive' } as const

/** Main navigation. Collapsed shows icons only; every item keeps its name as screen-reader text. */
export function Sidebar({ page, documentCount, unansweredCount, collapsed, onToggleCollapse, onNewChat, onNavigate, chats, chatModel, modelStatus = { status: 'checking', reason: null }, embeddingMismatch, onShowEmbeddingMismatch }: Props) {
  const label = collapsed ? 'sr-only' : undefined
  // Collapsed: icons centred and spaced apart.
  const row = collapsed ? `${item} justify-center` : item
  const stack = collapsed ? 'flex flex-col gap-2' : undefined
  const group = `px-2.5 pb-1.5 text-caption font-semibold uppercase tracking-wider text-muted-foreground ${collapsed ? 'sr-only' : ''}`
  // A link to an app page. A function, not a component, so the anchor stays in Sidebar's own element tree.
  const pageLink = (href: string, current: boolean, Icon: typeof FileTextIcon, text: string, tip = text) => (
    <WithTooltip label={tip} side="right" show={collapsed}>
      <a
        href={href}
        aria-current={current ? 'page' : undefined}
        onClick={(e) => {
          if (isPlainClick(e)) {
            e.preventDefault()
            navigate(href)
          }
          onNavigate?.()
        }}
        className={`${row} aria-[current=page]:bg-muted aria-[current=page]:font-semibold`}
      >
        <Icon aria-hidden="true" className="size-4 shrink-0" />
        <span className={label}>{text}</span>
      </a>
    </WithTooltip>
  )
  const CollapseIcon = collapsed ? PanelLeftOpenIcon : PanelLeftCloseIcon
  const collapseLabel = collapsed ? 'Expand sidebar' : 'Collapse sidebar'
  // The model card's marker. It stays while the documents' embedding model is not the configured one.
  const marker = (
    <WithTooltip label="Embedding model mismatch: show details" side="right" show={collapsed}>
      <button
        type="button"
        aria-label="Embedding model mismatch: show details"
        onClick={() => {
          onShowEmbeddingMismatch?.()
          onNavigate?.()
        }}
        className={`flex items-center gap-2 rounded-lg border border-warning-border bg-warning-muted text-xs font-semibold text-warning outline-none focus-visible:ring-3 focus-visible:ring-ring ${collapsed ? 'size-9 justify-center self-center' : 'mt-1 w-full px-2 py-1.5 text-left'}`}
      >
        <TriangleAlertIcon aria-hidden="true" className="size-3.5 shrink-0" />
        <span className={collapsed ? 'sr-only' : 'grow'}>Embeddings don't match</span>
        {!collapsed && <ChevronRightIcon aria-hidden="true" className="size-3.5 shrink-0" />}
      </button>
    </WithTooltip>
  )
  // The status in words, with its reason (if any) in a tooltip. It takes focus only then, so the keyboard reaches the reason.
  const status = (
    <span
      role="status"
      aria-label={modelStatus.reason ? `${statusText[modelStatus.status]}: ${modelStatus.reason}` : statusText[modelStatus.status]}
      tabIndex={modelStatus.reason ? 0 : undefined}
      className={`flex items-center gap-1.5 rounded-sm normal-case tracking-normal outline-none focus-visible:ring-3 focus-visible:ring-ring ${statusColor[modelStatus.status]}`}
    >
      <span aria-hidden="true" className="size-2 rounded-full bg-current" />
      {statusText[modelStatus.status]}
    </span>
  )
  const logo = (
    <>
      <img src="/favicon.svg" alt="" className="size-7 shrink-0" />
      <span className={label}>Plumbline</span>
    </>
  )
  return (
    <nav
      aria-label="Main"
      className={`flex h-full flex-col border-r border-border bg-background ${collapsed ? 'w-14 gap-6 p-2' : 'w-66 gap-5 px-3 py-3.5'}`}
    >
      {/* Collapsed: the expand button sits over the logo and shows on hover or focus. It stays
          focusable (opacity, not display), so keyboard users reach it. */}
      <div className={`group/head relative flex items-center gap-2 ${collapsed ? 'h-8 justify-center' : 'justify-between'}`}>
        {collapsed ? (
          <span className="flex items-center gap-2.5 px-1.5 text-lg font-semibold tracking-tight group-hover/head:opacity-0 group-has-[:focus-visible]/head:opacity-0">
            {logo}
          </span>
        ) : (
          // The same link and click handling as a page link, but it starts a new chat like the button below.
          <a
            href="/"
            aria-label="Plumbline, new chat"
            onClick={(e) => {
              if (!isPlainClick(e)) return
              e.preventDefault()
              onNewChat()
              onNavigate?.()
            }}
            className="flex min-h-9 items-center gap-2.5 rounded-lg px-1.5 text-lg font-semibold tracking-tight outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
          >
            {logo}
          </a>
        )}
        {onToggleCollapse && (
          <WithTooltip label={collapseLabel} side="right">
            <Button
              variant="ghost"
              size="icon"
              aria-label={collapseLabel}
              aria-expanded={!collapsed}
              onClick={onToggleCollapse}
              className={collapsed ? 'absolute inset-0 m-auto opacity-0 group-hover/head:opacity-100 group-has-[:focus-visible]/head:opacity-100' : undefined}
            >
              <CollapseIcon aria-hidden="true" />
            </Button>
          </WithTooltip>
        )}
      </div>

      <WithTooltip label="New chat" side="right" show={collapsed}>
        <button
          type="button"
          onClick={() => {
            onNewChat()
            onNavigate?.()
          }}
          className={`${row} justify-center bg-primary font-semibold text-primary-foreground hover:bg-primary/90 ${collapsed ? '' : 'min-h-10'}`}
        >
          <MessageSquarePlusIcon aria-hidden="true" className="size-4 shrink-0" />
          <span className={label}>New chat</span>
        </button>
      </WithTooltip>

      {chats && !collapsed && <ChatList chats={chats} onNavigate={onNavigate} />}

      <div className={stack}>
        <p className={group}>Knowledge</p>
        {pageLink('/app/documents', page === 'documents', FileTextIcon, `Documents (${documentCount})`)}
        {pageLink('/app/unanswered', page === 'unanswered', CircleHelpIcon, `Unanswered (${unansweredCount})`)}
        {pageLink('/app/connectors', page === 'connectors', PlugIcon, 'Connectors and quality')}
      </div>

      <div className="mt-auto flex flex-col gap-2.5">
        {pageLink('/app/settings', page === 'settings', SettingsIcon, 'Settings')}
        {chatModel && !collapsed && (
          <p className="flex flex-col gap-1.5 rounded-[10px] border border-border bg-card px-3 py-2.5 text-sm font-semibold">
            <span className="flex items-center justify-between text-caption font-semibold uppercase tracking-wider text-muted-foreground">
              Model
              {modelStatus.reason ? <WithTooltip label={modelStatus.reason}>{status}</WithTooltip> : status}
            </span>
            <span className="truncate">{chatModel}</span>
            {embeddingMismatch && marker}
          </p>
        )}
        {embeddingMismatch && (collapsed || !chatModel) && marker}
        <div className="border-t border-border pt-2.5">
          <WithTooltip label="Docs" side="right" show={collapsed}>
            <a href={DOCS_URL} target="_blank" rel="noreferrer" className={row}>
              <BookOpenIcon aria-hidden="true" className="size-4 shrink-0" />
              <span className={label}>Docs</span>
            </a>
          </WithTooltip>
        </div>
      </div>
    </nav>
  )
}
