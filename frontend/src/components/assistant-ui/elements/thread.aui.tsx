// Vendored from the assistant-ui registry (base-nova `thread`) and trimmed to
// what the /chat stream can produce: see ADR 0003. Removed: attachments,
// files, images, reasoning, tool calls, voice, branches, message editing,
// export, load-earlier and history loading. Feedback is our own component
// (feedback/FeedbackControls), not the kit part: see ADR 0003 amendment.

import { MarkdownText } from "@/components/assistant-ui/elements/markdown-text";
import { TooltipIconButton } from "@/components/assistant-ui/elements/tooltip-icon-button";
import { CutOffTooltip, DisabledReason } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import {
  ActionBarPrimitive,
  AuiIf,
  type AssistantState,
  ComposerPrimitive,
  ErrorPrimitive,
  MessagePrimitive,
  SuggestionPrimitive,
  ThreadPrimitive,
  useAuiState,
} from "@assistant-ui/react";
import {
  ArrowDownIcon,
  ArrowUpIcon,
  ArrowUpRightIcon,
  CheckIcon,
  CopyIcon,
  FileTextIcon,
  RefreshCwIcon,
  SquareIcon,
} from "lucide-react";
import { useContext, useMemo, type FC } from "react";
import { type Citation, type Scope } from "@/chat/adapter";
import { AddedToUnanswered } from "@/chat/AddedToUnanswered";
import { Citations } from "@/chat/Citations";
import { CitationContext, citationView } from "@/chat/citationView";
import { ScopeChip } from "@/chat/ScopeChip";
import { ScopeContext } from "@/chat/scopeContext";
import { ScopeNote } from "@/chat/ScopeNote";
import { FeedbackControls } from "@/feedback/FeedbackControls";

const isNewChatView = (s: AssistantState) => s.thread.messages.length === 0;

export const Thread: FC = () => {
  const isEmpty = useAuiState(isNewChatView);

  return (
    <ThreadPrimitive.Root
      className="aui-root aui-thread-root bg-background @container flex h-full flex-col"
      style={{
        ["--thread-max-width" as string]: "44rem",
        ["--composer-bg" as string]:
          "color-mix(in oklab, var(--color-muted) 30%, transparent)",
        ["--composer-radius" as string]: "1rem",
        ["--composer-padding" as string]: "8px",
      }}
    >
      <ThreadPrimitive.Viewport
        turnAnchor="top"
        data-slot="aui_thread-viewport"
        className="relative flex flex-1 flex-col overflow-x-auto overflow-y-scroll scroll-smooth"
      >
        <div
          className={cn(
            "mx-auto flex w-full max-w-(--thread-max-width) flex-1 flex-col px-4 pt-4",
            isEmpty && "justify-center",
          )}
        >
          <AuiIf condition={isNewChatView}>
            <ThreadWelcome />
          </AuiIf>

          <div
            data-slot="aui_message-group"
            className="mb-14 flex flex-col gap-y-6 empty:hidden"
          >
            <ThreadPrimitive.Messages>
              {() => <ThreadMessage />}
            </ThreadPrimitive.Messages>
          </div>

          <ThreadPrimitive.ViewportFooter
            className={cn(
              "aui-thread-viewport-footer bg-background flex flex-col gap-4 overflow-visible pb-4 md:pb-6",
              !isEmpty &&
                "sticky bottom-0 mt-auto rounded-t-(--composer-radius)",
            )}
          >
            <ThreadScrollToBottom />
            <Composer />
            <AuiIf condition={(s) => isNewChatView(s) && s.composer.isEmpty}>
              <ThreadSuggestions />
            </AuiIf>
          </ThreadPrimitive.ViewportFooter>
        </div>
      </ThreadPrimitive.Viewport>
    </ThreadPrimitive.Root>
  );
};

const ThreadMessage: FC = () => {
  const role = useAuiState((s) => s.message.role);
  return role === "user" ? <UserMessage /> : <AssistantMessage />;
};

const ThreadScrollToBottom: FC = () => {
  return (
    <ThreadPrimitive.ScrollToBottom asChild>
      <TooltipIconButton
        tooltip="Scroll to bottom"
        variant="outline"
        className="aui-thread-scroll-to-bottom dark:border-border dark:bg-background dark:hover:bg-accent absolute -top-12 z-10 self-center rounded-full p-4 disabled:invisible"
      >
        <ArrowDownIcon />
      </TooltipIconButton>
    </ThreadPrimitive.ScrollToBottom>
  );
};

const ThreadWelcome: FC = () => {
  return (
    <div className="aui-thread-welcome-root mb-6 flex flex-col px-2">
      <p className="aui-thread-welcome-message-inner fade-in slide-in-from-bottom-1 animate-in fill-mode-both text-2xl font-medium tracking-tight duration-200">
        Ask about your documents
      </p>
      <p className="text-muted-foreground mt-1 text-sm">
        Answers cite the passage they came from, or say the answer isn&apos;t in your documents.
      </p>
    </div>
  );
};

// Starter questions for the chat's scope, as a labelled group (design board "starter questions").
const ThreadSuggestions: FC = () => {
  const count = useAuiState((s) => s.suggestions.suggestions.length);
  const scope = useContext(ScopeContext);
  if (!count) return null;
  const heading = scope?.length
    ? `Questions from ${scope.map((c) => c.name).join(", ")}`
    : "Questions from your documents";
  return (
    <section aria-labelledby="starter-questions" className="aui-thread-welcome-suggestions flex w-full flex-col gap-2.5">
      <h2
        id="starter-questions"
        className="text-muted-foreground flex items-center gap-1.5 px-1 text-xs font-semibold tracking-wide"
      >
        <FileTextIcon aria-hidden className="size-3.5 shrink-0" />
        {heading}
      </h2>
      <div className="border-border divide-border flex flex-col divide-y rounded-2xl border p-1">
        <ThreadPrimitive.Suggestions>
          {() => <ThreadSuggestionItem />}
        </ThreadPrimitive.Suggestions>
      </div>
    </section>
  );
};

const ThreadSuggestionItem: FC = () => {
  const question = useAuiState((s) => s.suggestion.title);
  const source = useAuiState((s) => s.suggestion.label);
  return (
    <div className="aui-thread-welcome-suggestion-display fade-in slide-in-from-bottom-2 animate-in fill-mode-both duration-200">
      <SuggestionPrimitive.Trigger send asChild>
        <button
          type="button"
          aria-label={source ? `Ask: ${question} (from ${source})` : `Ask: ${question}`}
          className="aui-thread-welcome-suggestion group hover:bg-muted focus-visible:ring-ring flex min-h-14 w-full items-start gap-3.5 rounded-xl px-4 py-3.5 text-start transition-colors outline-none focus-visible:ring-2 motion-reduce:transition-none"
        >
          <span className="flex min-w-0 flex-1 flex-col gap-1.5">
            <CutOffTooltip label={question}>
              <SuggestionPrimitive.Title className="aui-thread-welcome-suggestion-text-1 text-foreground line-clamp-2 text-lead leading-snug font-medium" />
            </CutOffTooltip>
            <CutOffTooltip label={source}>
              <span className="aui-thread-welcome-suggestion-text-2 text-muted-foreground flex min-w-0 items-center gap-1.5 text-small empty:hidden">
                <FileTextIcon aria-hidden className="size-3.5 shrink-0" />
                <SuggestionPrimitive.Description className="truncate" />
              </span>
            </CutOffTooltip>
          </span>
          <span
            aria-hidden
            className="border-border text-muted-foreground group-hover:text-foreground mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg border transition-colors motion-reduce:transition-none"
          >
            <ArrowUpRightIcon className="size-4" />
          </span>
        </button>
      </SuggestionPrimitive.Trigger>
    </div>
  );
};

const Composer: FC = () => {
  return (
    <ComposerPrimitive.Root className="aui-composer-root relative flex w-full flex-col">
      <div
        data-slot="aui_composer-shell"
        className="border-foreground/10 focus-within:border-foreground/25 flex w-full cursor-text flex-col gap-2 rounded-(--composer-radius) border bg-(--composer-bg) p-(--composer-padding) transition-[border-color]"
      >
        <ScopeChip />
        <ComposerPrimitive.Input
          placeholder="Ask a question about your documents"
          className="aui-composer-input caret-primary placeholder:text-muted-foreground max-h-48 min-h-10 w-full resize-none bg-transparent px-2.5 py-1 text-base leading-6 outline-none"
          rows={1}
          autoFocus
          enterKeyHint="send"
          aria-label="Ask a question about your documents"
        />
        <ComposerAction />
      </div>
    </ComposerPrimitive.Root>
  );
};

const ComposerAction: FC = () => {
  // ComposerPrimitive.Send is disabled when the composer cannot send (empty), the thread is disabled, or it is running (then Stop shows instead).
  const canSend = useAuiState((s) => s.composer.canSend);
  return (
    <div className="aui-composer-action-wrapper relative flex items-center justify-end">
      <AuiIf condition={(s) => !s.composer.canCancel}>
        <DisabledReason reason={canSend ? undefined : "Type a question to send"}>
          <ComposerPrimitive.Send asChild>
            <TooltipIconButton
              tooltip="Send message"
              side="bottom"
              type="button"
              variant="default"
              size="icon"
              className="aui-composer-send size-7 rounded-full"
              aria-label="Send message"
            >
              <ArrowUpIcon className="aui-composer-send-icon size-4" />
            </TooltipIconButton>
          </ComposerPrimitive.Send>
        </DisabledReason>
      </AuiIf>
      <AuiIf condition={(s) => s.composer.canCancel}>
        <ComposerPrimitive.Cancel asChild>
          <TooltipIconButton
            tooltip="Stop generating"
            side="bottom"
            type="button"
            variant="default"
            size="icon"
            className="aui-composer-cancel size-7 rounded-full"
            aria-label="Stop generating"
          >
            <SquareIcon className="aui-composer-cancel-icon size-3.5 fill-current" />
          </TooltipIconButton>
        </ComposerPrimitive.Cancel>
      </AuiIf>
    </div>
  );
};

const MessageError: FC = () => {
  return (
    <MessagePrimitive.Error>
      <ErrorPrimitive.Root className="aui-message-error-root border-destructive bg-destructive/10 text-destructive dark:bg-destructive/5 mt-2 rounded-md border p-3 text-sm">
        <ErrorPrimitive.Message className="aui-message-error-message line-clamp-2" />
      </ErrorPrimitive.Root>
    </MessagePrimitive.Error>
  );
};

// One shared empty list: a selector that returns a fresh `[]` never compares
// equal, so the store re-renders until React gives up (blank screen).
const NO_CITATIONS: Citation[] = [];

const AssistantMessage: FC = () => {
  const citations = useAuiState(
    (s) => (s.message.metadata.custom?.citations as Citation[]) ?? NO_CITATIONS,
  );
  const text = useAuiState((s) =>
    s.message.content.map((p) => (p.type === "text" ? p.text : "")).join("\n"),
  );
  const messageId = useAuiState((s) => s.message.id);
  const running = useAuiState((s) => s.message.status?.type === "running");
  const view = useMemo(
    () => citationView(text, citations, messageId, !running),
    [text, citations, messageId, running],
  );
  const abstained = useAuiState((s) => s.message.metadata.custom?.abstained === true);
  // A refusal inside a scope is not added to Unanswered (the server skips it).
  const scoped = useAuiState((s) => !!(s.message.metadata.custom?.scope as Scope | undefined)?.length);
  const answerId = useAuiState(
    (s) => s.message.metadata.custom?.answerId as string | undefined,
  );

  return (
    <MessagePrimitive.Root
      data-slot="aui_assistant-message-root"
      data-role="assistant"
      className="fade-in slide-in-from-bottom-1 animate-in relative -mb-7.5 pb-7.5 duration-150 [contain-intrinsic-size:auto_200px] [content-visibility:auto]"
    >
      <div
        data-slot="aui_assistant-message-content"
        className="text-foreground px-2 leading-relaxed wrap-break-word"
      >
        <CitationContext.Provider value={view}>
          <MessagePrimitive.Parts components={{ Text: MarkdownText }} />
        </CitationContext.Provider>
        <Citations citations={citations} view={view} />
        <ScopeNote />
        <AddedToUnanswered abstained={abstained && !scoped} answerId={answerId} />
        <MessageError />
      </div>

      <div
        data-slot="aui_assistant-message-footer"
        className="ms-2 flex min-h-7.5 items-center pt-1.5"
      >
        <AssistantActionBar />
      </div>
    </MessagePrimitive.Root>
  );
};

const AssistantActionBar: FC = () => {
  // Only recorded answers have an id; the error path never gets one.
  const answerId = useAuiState(
    (s) => s.message.metadata.custom?.answerId as string | undefined,
  );
  return (
    <ActionBarPrimitive.Root
      hideWhenRunning
      autohide="not-last"
      className="aui-assistant-action-bar-root text-muted-foreground animate-in fade-in -ms-1 flex gap-1 duration-200"
    >
      <ActionBarPrimitive.Copy asChild>
        <TooltipIconButton tooltip="Copy">
          <AuiIf condition={(s) => s.message.isCopied}>
            <CheckIcon className="animate-in zoom-in-50 fade-in duration-200 ease-out" />
          </AuiIf>
          <AuiIf condition={(s) => !s.message.isCopied}>
            <CopyIcon className="animate-in zoom-in-75 fade-in duration-150" />
          </AuiIf>
        </TooltipIconButton>
      </ActionBarPrimitive.Copy>
      <ActionBarPrimitive.Reload asChild>
        <TooltipIconButton tooltip="Regenerate">
          <RefreshCwIcon />
        </TooltipIconButton>
      </ActionBarPrimitive.Reload>
      {answerId && <FeedbackControls answerId={answerId} />}
    </ActionBarPrimitive.Root>
  );
};

const UserMessage: FC = () => {
  return (
    <MessagePrimitive.Root
      data-slot="aui_user-message-root"
      className="fade-in slide-in-from-bottom-1 animate-in grid auto-rows-auto grid-cols-[minmax(72px,1fr)_auto] content-start gap-y-2 px-2 duration-150 [contain-intrinsic-size:auto_200px] [content-visibility:auto] [&:where(>*)]:col-start-2"
      data-role="user"
    >
      <div className="aui-user-message-content bg-muted text-foreground col-start-2 min-w-0 rounded-(--composer-radius) px-4 py-2 wrap-break-word empty:hidden">
        <MessagePrimitive.Parts />
      </div>
    </MessagePrimitive.Root>
  );
};
