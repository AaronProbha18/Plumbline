import { ArrowUpRightIcon, TriangleAlertIcon, XIcon } from 'lucide-react'
import { useState } from 'react'
import { WithTooltip } from '@/components/ui/tooltip'
import { isPlainClick, navigate } from '../shell/route'

type Props = { indexed: string[]; configured: string; onDismiss: () => void }

const DOCS = 'https://plumbline-docs.netlify.app/run/troubleshooting/#embedding-model-mismatch'
const bare = (id: string) => id.replace(/:latest$/, '')
const CHIP = 'max-w-full rounded-md bg-muted px-1.5 py-px font-mono text-xs break-all text-foreground'
const BUTTON =
  'inline-flex min-h-8 items-center gap-1.5 rounded-lg px-2.5 text-small font-semibold no-underline outline-none focus-visible:ring-3 focus-visible:ring-ring'

/**
 * A toast on the chat page when documents were indexed with another embedding model than the
 * configured one. It stays until dismissed: the problem does not go away by itself. Details holds
 * the two fixes.
 */
export function EmbeddingMismatchToast({ indexed, configured, onDismiss }: Props) {
  const [open, setOpen] = useState(false)
  // Plumbline compares ids as exact text, and Ollama may treat `x` and `x:latest` as one model (UNVERIFIED).
  const sameModelTwoWays = indexed.some((m) => m !== configured && bare(m) === bare(configured))
  return (
    <div
      role="status"
      aria-labelledby="embedding-mismatch-title"
      className="fixed right-6 bottom-6 z-50 flex max-h-[calc(100dvh-3rem)] w-[400px] max-w-[calc(100vw-3rem)] gap-3 max-sm:inset-x-3 max-sm:bottom-32 max-sm:w-auto max-sm:max-w-none overflow-y-auto rounded-[14px] border border-warning-border bg-card py-3.5 pr-3.5 pl-4 shadow-lg"
    >
      <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-warning-muted text-warning">
        <TriangleAlertIcon aria-hidden="true" className="size-4" />
      </span>
      <div className="flex min-w-0 grow flex-col gap-1.5 text-card-foreground">
        <p id="embedding-mismatch-title" className="text-sm leading-[1.4] font-semibold">
          Your documents use a different embedding model
        </p>
        <p className="text-small leading-normal text-muted-foreground">
          Answers may miss relevant passages until the setting matches.
        </p>
        <p className="flex flex-wrap items-center gap-1.5">
          {indexed.map((m) => (
            <code key={m} className={CHIP}>
              {m}
            </code>
          ))}
          <span aria-label="now configured as" className="text-xs text-muted-foreground">
            →
          </span>
          <code className={CHIP}>{configured}</code>
        </p>
        {open && (
          <div id="embedding-mismatch-details" className="flex flex-col gap-2 text-small leading-normal">
            {sameModelTwoWays && (
              <p className="text-muted-foreground">
                These may be the same model written two ways. Plumbline compares ids exactly, so write the setting the same
                way as when you indexed.
              </p>
            )}
            <p>
              <strong className="font-semibold">To fix:</strong> set <code className="font-mono text-xs">PLUMBLINE_EMBEDDINGS</code>{' '}
              back to the indexed model and restart, or delete the documents and upload them again. You can keep chatting
              meanwhile.
            </p>
            <a
              href="/app/documents"
              onClick={(e) => {
                if (isPlainClick(e)) {
                  e.preventDefault()
                  navigate('/app/documents')
                }
              }}
              className="self-start rounded-sm underline underline-offset-2 outline-none focus-visible:ring-3 focus-visible:ring-ring"
            >
              Go to Documents
            </a>
          </div>
        )}
        <div className="flex flex-wrap gap-2 pt-1">
          <a href={DOCS} target="_blank" rel="noreferrer" className={`${BUTTON} bg-primary text-primary-foreground hover:opacity-90`}>
            How to fix
            <ArrowUpRightIcon aria-hidden="true" className="size-3.5 shrink-0" />
          </a>
          <button
            type="button"
            aria-expanded={open}
            aria-controls="embedding-mismatch-details"
            onClick={() => setOpen(!open)}
            className={`${BUTTON} border border-border bg-card text-card-foreground hover:bg-muted`}
          >
            Details
          </button>
        </div>
      </div>
      <WithTooltip label="Dismiss">
        <button
          type="button"
          aria-label="Dismiss"
          onClick={onDismiss}
          className="flex size-7 shrink-0 items-center justify-center rounded-lg text-muted-foreground outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
        >
          <XIcon aria-hidden="true" className="size-[15px]" />
        </button>
      </WithTooltip>
    </div>
  )
}
