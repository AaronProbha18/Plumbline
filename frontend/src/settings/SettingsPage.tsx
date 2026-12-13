import { useState } from 'react'
import { PageBody, PageHeader } from '../shell/PageHeader'
import { DeleteEverything } from './DeleteEverything'

const DELETED = [
  'Chats and their answers, including quoted passages',
  'Feedback on answers',
  'Unanswered questions, open and dismissed',
  'Re-check history',
]
const KEPT = [
  'Documents, their indexed passages and starter questions, unless "Also delete documents" is ticked',
  'Collections (left empty if documents are deleted)',
  'A re-check that is still running',
  'Model and connector settings',
  'Your theme choice (stored in this browser)',
]

const heading = 'text-small font-semibold'
const list = 'mt-1.5 list-disc space-y-1 pl-5 text-sm'

/** Settings page: one section, "Your data", with the delete-everything danger card. `onDeleted` runs after a successful delete. */
export function SettingsPage({ onDeleted }: { onDeleted?: (includeDocuments: boolean) => void }) {
  const [includeDocuments, setIncludeDocuments] = useState(false)
  return (
    <>
      <PageHeader title="Settings" />
      <PageBody className="max-w-[44rem]">
        <section aria-labelledby="your-data" className="flex flex-col gap-4">
          <h2 id="your-data" className="text-heading font-semibold">
            Your data
          </h2>
          <div className="flex flex-col gap-4 rounded-xl border border-destructive/40 p-5">
            <div>
              <h3 className="text-lead font-semibold text-destructive">Delete everything</h3>
              <p className="mt-1 text-sm text-muted-foreground">Removes your history from this install. It can't be undone.</p>
            </div>
            <div>
              <h4 className={heading}>Deleted</h4>
              <ul className={list}>
                {DELETED.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className={heading}>Kept</h4>
              <ul className={list}>
                {KEPT.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <label className="flex w-fit items-center gap-2 text-sm font-medium">
              <input
                type="checkbox"
                checked={includeDocuments}
                onChange={(e) => setIncludeDocuments(e.target.checked)}
                className="size-4 accent-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              />
              Also delete documents
            </label>
            <DeleteEverything includeDocuments={includeDocuments} onDeleted={onDeleted} />
            <p className="text-small text-muted-foreground">
              If you ran <code>plumbline-feedback-export</code>, delete <code>evals/feedback/candidates.yaml</code> yourself. Plumbline doesn't manage that
              file.
            </p>
          </div>
        </section>
      </PageBody>
    </>
  )
}
