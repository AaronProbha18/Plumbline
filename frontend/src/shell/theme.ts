import { useState } from 'react'

const KEY = 'plumbline.theme'

export type Theme = 'system' | 'light' | 'dark'

// The order the sidebar control cycles through.
export const THEMES: readonly Theme[] = ['system', 'light', 'dark']

type Store = Pick<Storage, 'getItem' | 'setItem'>

// Storage can be missing or throw (private windows, blocked site data), even on access to
// `window.localStorage`, so callers pass a getter. The theme then follows the OS.
export function readTheme(storage: () => Store): Theme {
  try {
    const value = storage().getItem(KEY)
    return THEMES.find((t) => t === value) ?? 'system'
  } catch {
    return 'system'
  }
}

export function writeTheme(storage: () => Store, value: Theme): void {
  try {
    storage().setItem(KEY, value)
  } catch {
    // not persisted; ignore
  }
}

export const nextTheme = (theme: Theme): Theme => THEMES[(THEMES.indexOf(theme) + 1) % THEMES.length]

// index.html's inline script sets both attributes before first paint and follows OS changes while
// `data-theme-choice` is system. This applies a later choice the same way.
export function applyTheme(theme: Theme): void {
  const root = document.documentElement
  root.dataset.themeChoice = theme
  root.dataset.theme = theme === 'system' ? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : theme
}

const local = () => window.localStorage

// The attribute is the choice for this session, so it still holds when storage is blocked.
const current = (): Theme => {
  const set = typeof document === 'undefined' ? undefined : document.documentElement.dataset.themeChoice
  return THEMES.find((t) => t === set) ?? readTheme(local)
}

export function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState(current)
  const cycle = () => {
    const next = nextTheme(theme)
    writeTheme(local, next)
    applyTheme(next)
    setTheme(next)
  }
  return [theme, cycle]
}
