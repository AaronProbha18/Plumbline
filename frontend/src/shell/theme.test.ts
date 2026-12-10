import { describe, expect, it } from 'vitest'
import { readTheme, saveTheme, writeTheme } from './theme'

const memory = () => {
  const data = new Map<string, string>()
  return {
    data,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  }
}
const blocked = () => {
  throw new Error('blocked')
}
const broken = { getItem: blocked, setItem: blocked, removeItem: blocked }

describe('theme storage', () => {
  it('round-trips light and dark, and reads nothing as no choice', () => {
    const store = memory()
    expect(readTheme(() => store)).toBeNull()
    writeTheme(() => store, 'dark')
    expect(readTheme(() => store)).toBe('dark')
    writeTheme(() => store, 'light')
    expect(readTheme(() => store)).toBe('light')
    writeTheme(() => store, null)
    expect(readTheme(() => store)).toBeNull()
    expect(store.data.size).toBe(0)
  })

  it('treats a value it does not know as no choice', () => {
    const store = memory()
    store.setItem('plumbline.theme', 'system')
    expect(readTheme(() => store)).toBeNull()
  })

  it('swallows an error thrown while reaching storage itself', () => {
    expect(readTheme(blocked)).toBeNull()
    expect(() => writeTheme(blocked, 'dark')).not.toThrow()
    expect(() => writeTheme(blocked, null)).not.toThrow()
  })

  it('swallows storage errors', () => {
    expect(readTheme(() => broken)).toBeNull()
    expect(() => writeTheme(() => broken, 'dark')).not.toThrow()
    expect(() => writeTheme(() => broken, null)).not.toThrow()
  })
})

describe('saveTheme', () => {
  it('stores a theme that differs from the OS, and removes the key when it matches', () => {
    const store = memory()
    expect(saveTheme(() => store, 'dark', 'light')).toBe(true)
    expect(store.data.get('plumbline.theme')).toBe('dark')
    expect(saveTheme(() => store, 'light', 'light')).toBe(false)
    expect(store.data.has('plumbline.theme')).toBe(false)
  })

  it('still reports the choice when storage is blocked', () => {
    expect(saveTheme(() => broken, 'dark', 'light')).toBe(true)
    expect(saveTheme(() => broken, 'light', 'light')).toBe(false)
  })
})
