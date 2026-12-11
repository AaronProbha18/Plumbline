import { useState } from 'react'
import { useConversation } from './conversations/useConversation'
import { useConversations } from './conversations/useConversations'
import { useDocuments } from './documents/useDocuments'
import { useQuality } from './quality/useQuality'
import { useUnanswered } from './unanswered/useUnanswered'
import { AppShell } from './shell/AppShell'
import { useCollapsed } from './shell/collapsed'
import { adopt, newChat, syncTarget, type Target } from './shell/chatTarget'
import { useChatModel, useEmbeddingStatus, useModelStatus } from './shell/health'
import { navigate, replace, useChatId, useRoute } from './shell/route'

export default function App() {
  const page = useRoute()
  const chatId = useChatId()
  const [collapsed, toggleCollapsed] = useCollapsed()
  const documents = useDocuments()
  const quality = useQuality()
  const chatModel = useChatModel()
  const { status: modelStatus, recheck } = useModelStatus()
  // Re-read after the documents change: deleting the mismatched ones clears it.
  const embeddingStatus = useEmbeddingStatus(documents.documents.length)
  const conversations = useConversations()
  const unanswered = useUnanswered(30)
  // What the chat shows. It follows the URL only while the chat page is open, so the chat
  // survives a visit to Documents; a new `key` remounts it.
  const [target, setTarget] = useState<Target>(() => syncTarget({ key: 0, adopted: false }, chatId))
  const [notice, setNotice] = useState('') // the success message after delete everything
  const next = page === 'chat' ? syncTarget(target, chatId) : target
  if (next !== target) setTarget(next)
  const saved = useConversation(next.id && !next.adopted ? next.id : undefined)
  const startNewChat = () => {
    navigate('/')
    setTarget((t) => newChat(t))
  }

  return (
    <AppShell
      page={page}
      collapsed={collapsed}
      onToggleCollapse={toggleCollapsed}
      chat={next}
      saved={saved}
      onConversation={(id) => {
        setTarget((t) => adopt(t, id))
        replace(`/app/chats/${encodeURIComponent(id)}`)
        conversations.refresh()
      }}
      onNewChat={startNewChat}
      chats={{
        items: conversations.conversations,
        loadFailed: !!conversations.message,
        onRetry: conversations.refresh,
        currentId: page === 'chat' ? next.id : undefined,
        onRename: (id, title) => void conversations.rename(id, title),
        onDelete: (id) => {
          const chat = conversations.conversations.find((c) => c.conversation_id === id)
          if (!chat) return
          // The open chat moves to a new chat when its toast appears; Undo returns to it (nothing else can have opened meanwhile: any move sends the delete).
          conversations.remove(
            chat,
            id === next.id
              ? { onHide: startNewChat, onUnhide: () => window.location.pathname === '/' && navigate(`/app/chats/${encodeURIComponent(id)}`) }
              : undefined,
          )
        },
      }}
      unansweredCount={unanswered.counts.open}
      onAnswer={unanswered.refresh}
      documents={documents}
      quality={quality}
      chatModel={chatModel}
      modelStatus={modelStatus}
      embeddingStatus={embeddingStatus}
      onChatError={recheck}
      onDataDeleted={(includeDocuments) => {
        // A new chat is an empty thread with its own scope, so the scope switcher shows All documents again.
        startNewChat()
        conversations.refresh()
        unanswered.refresh()
        if (includeDocuments) documents.refresh()
        setNotice(includeDocuments ? 'Your history and documents were deleted.' : 'Your history was deleted.')
      }}
      notice={notice}
      onDismissNotice={() => setNotice('')}
    />
  )
}
