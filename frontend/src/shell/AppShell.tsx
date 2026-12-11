import { Button } from '@/components/ui/button'
import { useCallback, useEffect } from 'react'
import { ScopedChat } from '../chat/ScopedChat'
import { FirstRun } from '../chat/FirstRun'
import { DocumentsPage } from '../documents/DocumentsPage'
import type { useDocuments } from '../documents/useDocuments'
import { ConnectorsPage } from '../connectors/ConnectorsPage'
import type { ChatsProps } from '../conversations/ChatList'
import type { Saved } from '../conversations/useConversation'
import { SettingsPage } from '../settings/SettingsPage'
import { UnansweredPage } from '../unanswered/UnansweredPage'
import type { useQuality } from '../quality/useQuality'
import type { Target } from './chatTarget'
import type { EmbeddingStatus, ModelStatus } from './health'
import { navigate, type Page } from './route'
import { Sidebar } from './Sidebar'
import { SidebarDrawer } from './SidebarDrawer'
import { DOCS_URL } from '@/lib/docsSite'
import { Toaster } from '../toast/Toaster'
import { useToast } from '../toast/useToast'

type Props = {
  page: Page
  collapsed: boolean
  onToggleCollapse: () => void
  chat: Target
  saved: Saved // the saved chat being opened; unused for a new or just-saved chat
  onConversation: (id: string) => void
  onNewChat: () => void
  chats?: ChatsProps
  unansweredCount: number
  onAnswer?: () => void // after every chat answer, dismiss or restore, so the count can refresh
  documents: ReturnType<typeof useDocuments>
  quality: ReturnType<typeof useQuality>
  chatModel?: string | null
  modelStatus?: ModelStatus
  embeddingStatus?: EmbeddingStatus | null // null until loaded, or when the check failed
  onChatError?: () => void // a chat answer ended in an error event
  onDataDeleted?: (includeDocuments: boolean) => void // Settings: delete everything succeeded
  notice?: string // a success message shown above the page; '' for none
  onDismissNotice?: () => void
}

/** Sidebar plus one page. The chat stays mounted (hidden) while Documents shows, so it survives navigation. */
export function AppShell({
  page,
  collapsed,
  onToggleCollapse,
  chat,
  saved,
  onConversation,
  onNewChat,
  chats,
  unansweredCount,
  onAnswer,
  documents,
  quality,
  chatModel,
  modelStatus,
  embeddingStatus,
  onChatError,
  onDataDeleted,
  notice,
  onDismissNotice,
}: Props) {
  const count = documents.documents.length
  // The mismatch is a warning toast, shown when the status first says so and again for a different mismatch; the marker in the
  // sidebar reopens it. Keyed on the two model strings, not the status object, so a refetch does not bring back a dismissed toast.
  const toast = useToast()
  const mismatch = embeddingStatus?.status === 'mismatch'
  const configured = embeddingStatus?.configured ?? ''
  const indexedKey = embeddingStatus?.indexed.join(',') ?? ''
  const showMismatch = useCallback(
    () =>
      toast.show({
        variant: 'warning',
        key: 'embedding-mismatch',
        title: 'Your documents use a different embedding model',
        detail: 'Answers may miss relevant passages until the setting matches.',
        mono: `${indexedKey.replaceAll(',', ', ')} \u2192 ${configured}`,
        actions: [
          { label: 'How to fix', onClick: () => void window.open(`${DOCS_URL}run/troubleshooting/#embedding-model-mismatch`, '_blank', 'noopener') },
          { label: 'Go to Documents', onClick: () => navigate('/app/documents') },
        ],
      }),
    [toast, configured, indexedKey],
  )
  useEffect(() => {
    if (mismatch && configured) showMismatch()
    else toast.dismiss('embedding-mismatch') // the mismatch is gone (say, the documents were deleted)
  }, [mismatch, configured, showMismatch, toast])
  const firstRun = documents.loaded && count === 0 && !documents.message
  const opening = chat.id !== undefined && !chat.adopted // a saved chat is being opened
  // The list is the source for the title, so a rename shows here as soon as it refreshes.
  const title =
    chats?.items.find((c) => c.conversation_id === chat.id)?.title ??
    (saved.status === 'found' ? saved.conversation.title : 'New chat')
  return (
    <div className="flex h-dvh">
      {/* First, so it is subscribed before any page's mount effect shows a toast: the manager keeps none for a late region. */}
      <Toaster />
      <div className="hidden md:block">
        <Sidebar
          page={page}
          documentCount={count}
          unansweredCount={unansweredCount}
          collapsed={collapsed}
          onToggleCollapse={onToggleCollapse}
          onNewChat={onNewChat}
          chats={chats}
          chatModel={chatModel}
          modelStatus={modelStatus}
          embeddingMismatch={mismatch}
          onShowEmbeddingMismatch={showMismatch}
        />
      </div>
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Below md the sidebar is hidden: this bar holds the menu button and the app name, so it never holds the button alone. */}
        <div className="flex items-center gap-1 border-b border-border p-1 md:hidden">
          <SidebarDrawer page={page} documentCount={count} unansweredCount={unansweredCount} onNewChat={onNewChat} chats={chats} chatModel={chatModel} modelStatus={modelStatus} embeddingMismatch={mismatch} onShowEmbeddingMismatch={showMismatch} />
          <span className="flex items-center gap-2 text-lg font-semibold tracking-tight">
            <img src="/favicon.svg" alt="" className="size-6 shrink-0" />
            Plumbline
          </span>
        </div>
        {/* Always mounted, so a screen reader announces the text when it appears. */}
        <div className={notice ? 'flex items-center gap-3 border-b border-border bg-muted px-4 py-2' : undefined}>
          {/* #212 replaces this with a success toast */}
          <p role="status" className="flex-1 text-sm text-foreground">
            {notice}
          </p>
          {notice && (
            <Button type="button" variant="ghost" size="sm" onClick={onDismissNotice}>
              Dismiss
            </Button>
          )}
        </div>
        {documents.loaded && (
          <div hidden={page !== 'chat' || firstRun} className="min-h-0 flex-1">
            {opening && saved.status === 'loading' && <p role="status" className="p-6 text-sm text-muted-foreground">Loading chat</p>}
            {opening && saved.status === 'not-found' && <p className="p-6 text-sm">Conversation not found</p>}
            {opening && saved.status === 'error' && <p className="p-6 text-sm">Couldn't load this chat. Try again.</p>}
            {(!opening || saved.status === 'found') && (
              <ScopedChat
                key={chat.key}
                title={title}
                documentCount={count}
                saved={saved.status === 'found' ? saved.conversation : undefined}
                onConversation={onConversation}
                onAnswer={onAnswer}
                onError={onChatError}
              />
            )}
          </div>
        )}
        {page === 'chat' && firstRun && (
          <div className="min-h-0 flex-1">
            <FirstRun
              onIndexed={documents.refresh}
            />
          </div>
        )}
        {page === 'documents' && (
          <div className="min-h-0 flex-1 overflow-y-auto">
            <DocumentsPage {...documents} />
          </div>
        )}
        {page === 'connectors' && (
          <div className="min-h-0 flex-1 overflow-y-auto">
            <ConnectorsPage quality={quality.quality} qualityMessage={quality.message} qualityRetry={quality.retry} documents={documents.documents} />
          </div>
        )}
        {page === 'unanswered' && (
          <div className="min-h-0 flex-1 overflow-y-auto">
            <UnansweredPage onChanged={onAnswer} />
          </div>
        )}
        {page === 'settings' && (
          <div className="min-h-0 flex-1 overflow-y-auto">
            <SettingsPage onDeleted={onDataDeleted} />
          </div>
        )}
      </div>
    </div>
  )
}
