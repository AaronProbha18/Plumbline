import { useSyncExternalStore } from 'react'

const KEY = 'plumbline.theme'

export type Theme = 'light' | 'dark'

type Store = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>

// Storage can be missing or throw (private windows, blocked site data), even on access to
// `window.localStorage`, so callers pass a getter. No stored theme means: follow the OS.
export function readTheme(storage: () => Store): Theme | null {
  try {
    const value = storage().getItem(KEY)
    return value === 'light' || value === 'dark' ? value : null
  } catch {
    return null
  }
}

export function writeTheme(storage: () => Store, value: Theme | null): void {
  try {
    if (value) storage().setItem(KEY, value)
    else storage().removeItem(KEY)
  } catch {
    // not persisted; ignore
  }
}

/** Stores `next` unless it is what the OS already shows, in which case the key is removed. Returns whether the choice is pinned. */
export function saveTheme(storage: () => Store, next: Theme, os: Theme): boolean {
  const pinned = next !== os
  writeTheme(storage, pinned ? next : null)
  return pinned
}

const osTheme = (): Theme => (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')

// index.html's inline script sets `data-theme` before first paint and follows OS changes until
// `data-theme-pinned` is present. The attribute, not storage, says whether the OS is followed, so it also
// holds for a session whose storage is blocked.
export function applyTheme(theme: Theme, pinned: boolean): void {
  const root = document.documentElement
  root.dataset.theme = theme
  if (pinned) root.dataset.themePinned = ''
  else delete root.dataset.themePinned
}

const local = () => window.localStorage

function subscribe(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange)
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
  return () => observer.disconnect()
}

/** The theme on `<html>`: every toggle on the page, and an OS change, read the same attribute. */
export function useTheme(): [Theme, () => void] {
  const dark = useSyncExternalStore(
    subscribe,
    () => document.documentElement.dataset.theme === 'dark',
    () => false,
  )
  const theme: Theme = dark ? 'dark' : 'light'
  const toggle = () => {
    const next: Theme = dark ? 'light' : 'dark'
    applyTheme(next, saveTheme(local, next, osTheme()))
  }
  return [theme, toggle]
}
