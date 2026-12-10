import { useState } from 'react'
import { Button } from '@/components/ui/button'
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
  // Dismissed per mismatch, held here because the chat remounts for each chat; a different mismatch shows again.
  const mismatchKey = embeddingStatus ? `${embeddingStatus.configured}|${embeddingStatus.indexed.join(',')}` : null
  const [dismissedKey, setDismissedKey] = useState<string | null>(null)
  const mismatch = embeddingStatus?.status === 'mismatch'
  // The sidebar marker reopens the toast, which lives on the chat page: go back to the open chat from elsewhere.
  const showMismatch = () => {
    setDismissedKey(null)
    if (page !== 'chat') navigate(chat.id ? `/app/chats/${encodeURIComponent(chat.id)}` : '/')
  }
  const firstRun = documents.loaded && count === 0 && !documents.message
  const opening = chat.id !== undefined && !chat.adopted // a saved chat is being opened
  // The list is the source for the title, so a rename shows here as soon as it refreshes.
  const title =
    chats?.items.find((c) => c.conversation_id === chat.id)?.title ??
    (saved.status === 'found' ? saved.conversation.title : 'New chat')
  return (
    <div className="flex h-dvh">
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
        <div className="border-b border-border p-1 md:hidden">
          <SidebarDrawer page={page} documentCount={count} unansweredCount={unansweredCount} onNewChat={onNewChat} chats={chats} chatModel={chatModel} modelStatus={modelStatus} embeddingMismatch={mismatch} onShowEmbeddingMismatch={showMismatch} />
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
                embeddingStatus={mismatchKey === dismissedKey ? null : embeddingStatus}
                onDismissEmbedding={() => setDismissedKey(mismatchKey)}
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
            <ConnectorsPage quality={quality.quality} qualityMessage={quality.message} documents={documents.documents} />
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
