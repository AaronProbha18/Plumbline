/// <reference types="node" /> // this test reads src/ from disk
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, it } from 'vitest'

// A page that cannot load its data is an empty state: it stays inline with a Try again button, not a toast.
// Hand-made messages go through useToast (docs/guides/frontend-development-guide.md, "Toasts").
// To keep a message inline, add its file here with the reason, and say why in the PR.
const ALLOWED: Record<string, string> = {
  'collections/CollectionActions.tsx': 'validation next to the rename field',
  'collections/CollectionsPanel.tsx': 'screen-reader-only count of collections',
  'collections/NewCollectionDialog.tsx': 'validation next to the name field',
  'connectors/ConnectorCard.tsx': 'per-card state',
  'connectors/ConnectorsPage.tsx': 'loading and empty states, and a page that cannot load (with Try again)',
  'conversations/ChatList.tsx': 'the chat list that cannot load (with Try again)',
  'documents/DocumentsPage.tsx': '"Uploading..." and a list that cannot load (with Try again)',
  'settings/DeleteEverything.tsx': 'the failure message inside the confirm dialog, next to its field',
  'shell/AppShell.tsx': 'loading state of a chat',
  'shell/Sidebar.tsx': 'embedding-model marker',
  'unanswered/UnansweredPage.tsx': 'running progress, per-row state and a list that cannot load (with Try again)',
}

const root = fileURLToPath(new URL('..', import.meta.url))
const HAND_MADE = /role=["']status["']|role:\s*["']status["']|role=\{[^}]*["']status["']/

function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const path = `${dir}${e.name}`
    if (e.isDirectory()) return e.name === 'toast' ? [] : sources(`${path}/`)
    return /\.tsx?$/.test(e.name) && !/\.test\.tsx?$/.test(e.name) ? [path] : []
  })
}

it('has no hand-made role="status" outside the allowlist', () => {
  const found = sources(root)
    .filter((p) => HAND_MADE.test(readFileSync(p, 'utf-8')))
    .map((p) => p.slice(root.length))
    .sort()

  expect(found.filter((f) => !(f in ALLOWED))).toEqual([])
})

it('allowlists only files that still have one', () => {
  const found = new Set(
    sources(root)
      .filter((p) => HAND_MADE.test(readFileSync(p, 'utf-8')))
      .map((p) => p.slice(root.length)),
  )

  expect(Object.keys(ALLOWED).filter((f) => !found.has(f))).toEqual([])
})
