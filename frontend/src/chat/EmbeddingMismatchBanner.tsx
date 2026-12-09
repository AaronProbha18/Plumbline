type Props = { indexed: string[]; configured: string }

/** Above the chat when documents were indexed with another embedding model than the configured one. */
export function EmbeddingMismatchBanner({ indexed, configured }: Props) {
  return (
    <div role="status" className="shrink-0 border-b border-border bg-muted px-4 py-3 text-sm text-foreground">
      <p className="font-semibold">Your documents were indexed with a different embedding model</p>
      <p className="mt-1">
        They were indexed with {indexed.join(', ')}, but {configured} is configured. Answers may be poor until you
        switch the PLUMBLINE_EMBEDDINGS setting back to the indexed model, or delete the documents and upload them
        again. You can keep chatting meanwhile.
      </p>
    </div>
  )
}
