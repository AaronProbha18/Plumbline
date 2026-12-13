import { UploadIcon } from 'lucide-react'
import { useState } from 'react'
import { Button, buttonVariants } from '@/components/ui/button'
import { trySamples } from '../documents/useDocuments'
import { isPlainClick, navigate } from '../shell/route'
import { useToast } from '../toast/useToast'

const STEPS = [
  { title: 'Add documents', text: 'PDF or Word. They stay on your machine.' },
  { title: 'Ask a question', text: 'In your own words, like asking a colleague.' },
  { title: 'Check the source', text: 'Open the cited passage to see where the answer came from.' },
]

type ViewProps = { busy: boolean; onUpload: () => void; onTry: () => void }

export function FirstRunView({ busy, onUpload, onTry }: ViewProps) {
  return (
    <div className="flex h-full items-center justify-center overflow-y-auto p-10">
      <div className="flex w-full max-w-[40rem] flex-col items-center gap-5 text-center">
        <img src="/favicon.svg" alt="" className="size-14 shrink-0" />
        <h1 className="text-display font-semibold tracking-[-0.02em]">Ask questions about your documents</h1>
        <p className="text-base leading-[1.6] text-muted-foreground">
          Every answer cites the passage it came from, or says the answer isn&apos;t in your documents.
        </p>
        <div className="flex flex-wrap justify-center gap-3">
          <a
            href="/app/documents"
            onClick={(e) => {
              if (isPlainClick(e)) {
                e.preventDefault()
                onUpload()
              }
            }}
            className={buttonVariants({ className: 'h-10 gap-2 px-4 font-semibold' })}
          >
            <UploadIcon aria-hidden="true" />
            Upload documents
          </a>
          <Button variant="outline" disabled={busy} onClick={onTry} className="h-10 gap-2 px-4 font-semibold">
            Try the sample documents
          </Button>
        </div>
        <p className="text-small text-muted-foreground">
          The samples are four short documents from a fictional outdoor-gear shop.
        </p>
        <ol className="mt-3 flex w-full flex-wrap gap-3 text-left">
          {STEPS.map(({ title, text }, i) => (
            <li key={title} className="flex min-w-[180px] flex-1 flex-col gap-1.5 rounded-xl border border-border p-4">
              <span className="inline-flex size-6 items-center justify-center rounded-full bg-muted text-xs font-bold text-foreground">
                {i + 1}
              </span>
              <p className="text-sm font-semibold">{title}</p>
              <p className="text-small leading-normal text-muted-foreground">{text}</p>
            </li>
          ))}
        </ol>
      </div>
    </div>
  )
}

/** The chat area when no documents are indexed. `onIndexed` runs after the samples are in. */
export function FirstRun({ onIndexed }: { onIndexed: () => void }) {
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  async function onTry() {
    setBusy(true)
    const failure = await trySamples()
    setBusy(false)
    if (failure) {
      toast.show({
        variant: 'error',
        key: 'samples-failed',
        title: "Couldn't add the sample documents",
        detail: 'Check the connection and try again.',
        actions: [{ label: 'Try again', onClick: () => void onTry() }],
      })
      return
    }
    toast.show({ variant: 'success', title: 'Added the sample documents' })
    onIndexed()
  }

  return <FirstRunView busy={busy} onUpload={() => navigate('/app/documents')} onTry={onTry} />
}
