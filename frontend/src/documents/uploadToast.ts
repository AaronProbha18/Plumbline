import { toasts } from '../toast/useToast'
import type { UploadOutcome } from '../upload/api'

let failed = 0 // failures in the open "wasn't added" toast; it starts again when that toast closes

/** The toast for one file's upload result. Failures share one toast, which counts them. Never shows the server's text. */
export function showUploadResult(file: File, outcome: UploadOutcome, retry: () => void): void {
  const name = `'${file.name}'`
  if (outcome.kind === 'indexed') return void toasts.show({ variant: 'success', title: `Added ${name}` })
  if (outcome.kind === 'already-indexed') return void toasts.show({ variant: 'info', title: `${name} is already indexed` })

  failed++
  const common = { variant: 'error', key: 'upload-failed', onClose: () => (failed = 0) } as const
  if (failed > 1) return void toasts.show({ ...common, title: `${failed} files weren't added`, detail: "Check the files and try again." })
  if (outcome.kind === 'unsupported') toasts.show({ ...common, title: `${name} isn't a PDF or Word file`, detail: outcome.detail })
  else if (outcome.kind === 'unreadable') toasts.show({ ...common, title: `Couldn't read ${name}`, detail: 'Check that the file opens, then try again.' })
  else if (outcome.kind === 'embedding-mismatch')
    toasts.show({ ...common, title: `${name} wasn't added`, detail: 'Your documents use a different embedding model. See the warning in the chat.' })
  else toasts.show({ ...common, title: `Couldn't upload ${name}`, detail: 'Check the connection and try again.', actions: [{ label: 'Try again', onClick: retry }] })
}
