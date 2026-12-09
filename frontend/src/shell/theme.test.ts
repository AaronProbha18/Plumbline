import { describe, expect, it } from 'vitest'
import { nextTheme, readTheme, writeTheme } from './theme'

const memory = () => {
  const data = new Map<string, string>()
  return { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) }
}
const broken = {
  getItem: () => {
    throw new Error('blocked')
  },
  setItem: () => {
    throw new Error('blocked')
  },
}

describe('theme storage', () => {
  it('round-trips and defaults to system', () => {
    const store = memory()
    expect(readTheme(() => store)).toBe('system')
    writeTheme(() => store, 'dark')
    expect(readTheme(() => store)).toBe('dark')
    writeTheme(() => store, 'light')
    expect(readTheme(() => store)).toBe('light')
  })

  it('falls back to system for a value it does not know', () => {
    const store = memory()
    store.setItem('plumbline.theme', 'sepia')
    expect(readTheme(() => store)).toBe('system')
  })

  it('swallows an error thrown while reaching storage itself', () => {
    const unreachable = () => {
      throw new Error('blocked')
    }
    expect(readTheme(unreachable)).toBe('system')
    expect(() => writeTheme(unreachable, 'dark')).not.toThrow()
  })

  it('swallows storage errors', () => {
    expect(readTheme(() => broken)).toBe('system')
    expect(() => writeTheme(() => broken, 'dark')).not.toThrow()
  })
})

describe('theme cycle', () => {
  it('goes system -> light -> dark -> system', () => {
    expect(nextTheme('system')).toBe('light')
    expect(nextTheme('light')).toBe('dark')
    expect(nextTheme('dark')).toBe('system')
  })
})
