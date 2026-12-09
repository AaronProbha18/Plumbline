import { XIcon } from 'lucide-react'
import { isPlainClick, navigate } from '../shell/route'

type Props = { indexed: string[]; configured: string; onDismiss: () => void }

const DOCS = 'https://plumbline-docs.netlify.app/run/troubleshooting/#embedding-model-mismatch'
const bare = (id: string) => id.replace(/:latest$/, '')
const CODE = 'inline-block max-w-full break-all rounded-md border border-border bg-background px-2 py-0.5 font-mono text-[13px] text-foreground'
const LINK =
  'inline-flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-sm font-medium outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring'

/** A toast on the chat page when documents were indexed with another embedding model than the configured one. It stays until dismissed: the problem does not go away by itself. */
export function EmbeddingMismatchToast({ indexed, configured, onDismiss }: Props) {
  // Plumbline compares ids as exact text, and Ollama may treat `x` and `x:latest` as one model (UNVERIFIED).
  const sameModelTwoWays = indexed.some((m) => m !== configured && bare(m) === bare(configured))
  return (
    <div className="pointer-events-none fixed top-[4.5rem] right-4 z-50 w-[min(30rem,calc(100vw-2rem))]">
      <section
        role="status"
        aria-labelledby="embedding-mismatch-title"
        className="pointer-events-auto relative flex max-h-[calc(100dvh-6rem)] gap-3.5 overflow-y-auto rounded-xl border border-warning-border bg-warning-muted px-[18px] py-4 shadow-lg"
      >
        <svg
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
          className="mt-px shrink-0 text-warning"
        >
          <path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
          <path d="M12 9v4" />
          <path d="M12 17h.01" />
        </svg>
        <button
          type="button"
          aria-label="Dismiss"
          onClick={onDismiss}
          className="absolute top-2 right-2 flex size-8 items-center justify-center rounded-md text-foreground outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
        >
          <XIcon aria-hidden="true" className="size-4" />
        </button>
        <div className="flex min-w-0 grow flex-col gap-2.5 pr-6 text-sm leading-[1.55] text-foreground">
          <h2 id="embedding-mismatch-title" className="text-[15px] leading-[1.4] font-semibold text-warning">
            Answers may be off: your documents use a different embedding model
          </h2>
          <p>
            Search matches your question against your documents using the same model they were indexed with. Right now the
            two differ, so relevant passages can be missed.
          </p>
          <dl className="grid grid-cols-[max-content_1fr] items-center gap-x-3 gap-y-1.5 text-[13px]">
            <dt className="text-muted-foreground">Indexed with</dt>
            <dd className="min-w-0">
              {indexed.map((m) => (
                <code key={m} className={`${CODE} mr-1.5`}>
                  {m}
                </code>
              ))}
            </dd>
            <dt className="text-muted-foreground">Configured now</dt>
            <dd className="min-w-0">
              <code className={CODE}>{configured}</code>
            </dd>
          </dl>
          {sameModelTwoWays && (
            <p className="text-[13px] leading-normal text-muted-foreground">
              These may be the same model written two ways. Plumbline compares ids exactly, so write the setting the same way as
              when you indexed.
            </p>
          )}
          <p>
            <strong className="font-semibold">To fix:</strong> set <code className="font-mono text-[13px]">PLUMBLINE_EMBEDDINGS</code>{' '}
            back to the indexed model and restart, or delete the documents and upload them again. You can keep chatting
            meanwhile.
          </p>
          <div className="flex flex-wrap gap-2 pt-0.5">
            <a
              href={DOCS}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-warning-border bg-background px-3 text-sm font-semibold text-foreground no-underline outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
            >
              How to fix this
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M7 17L17 7" />
                <path d="M8 7h9v9" />
              </svg>
            </a>
            <a
              href="/app/documents"
              onClick={(e) => {
                if (isPlainClick(e)) {
                  e.preventDefault()
                  navigate('/app/documents')
                }
              }}
              className={LINK}
            >
              Go to Documents
            </a>
          </div>
        </div>
      </section>
    </div>
  )
}
