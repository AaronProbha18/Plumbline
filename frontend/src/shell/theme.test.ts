import { describe, expect, it } from 'vitest'
import { saveTheme, writeTheme } from './theme'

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
  it('stores light and dark, and removes the key for no choice', () => {
    const store = memory()
    writeTheme(() => store, 'dark')
    expect(store.data.get('plumbline.theme')).toBe('dark')
    writeTheme(() => store, 'light')
    expect(store.data.get('plumbline.theme')).toBe('light')
    writeTheme(() => store, null)
    expect(store.data.size).toBe(0)
  })

  it('swallows an error thrown while reaching storage itself', () => {
    expect(() => writeTheme(blocked, 'dark')).not.toThrow()
    expect(() => writeTheme(blocked, null)).not.toThrow()
  })

  it('swallows storage errors', () => {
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
