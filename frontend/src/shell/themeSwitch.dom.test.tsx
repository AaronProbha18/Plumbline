// @vitest-environment jsdom
/// <reference types="node" />
// The "Theme switch" scenarios of the app-shell spec. They run the inline script from index.html.
import { act, cleanup } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const html = readFileSync(join(import.meta.dirname, '../../index.html'), 'utf-8')
const inline = /<script>([\s\S]*?)<\/script>/.exec(html)?.[1] ?? ''
const root = document.documentElement

let osDark = false
let onOsChange: (() => void) | undefined
// oxlint-disable-next-line no-eval -- the script under test is a plain classic script, not a module
const loadScript = () => (0, eval)(inline)
const store = (initial: Record<string, string> = {}) => {
  const data = new Map(Object.entries(initial))
  return { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) }
}

beforeEach(() => {
  osDark = false
  onOsChange = undefined
  vi.stubGlobal('matchMedia', () => ({
    get matches() {
      return osDark
    },
    addEventListener: (_: string, fn: () => void) => (onOsChange = fn),
  }))
  vi.stubGlobal('localStorage', store())
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  delete root.dataset.theme
  delete root.dataset.themePinned
})

describe('inline script in index.html', () => {
  it('shows the OS scheme when no theme is stored, and keeps following it', () => {
    osDark = true
    loadScript()
    expect(root.dataset.theme).toBe('dark')

    osDark = false
    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('light')
  })

  it('applies a stored theme over the OS scheme, and ignores OS changes', () => {
    osDark = true
    vi.stubGlobal('localStorage', store({ 'plumbline.theme': 'light' }))
    loadScript()
    expect(root.dataset.theme).toBe('light')

    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('light')
  })

  it('treats a stored value other than light or dark as no choice', () => {
    osDark = true
    vi.stubGlobal('localStorage', store({ 'plumbline.theme': 'system' }))
    loadScript()
    expect(root.dataset.theme).toBe('dark')
  })

  it('follows the OS when storage throws on access', () => {
    osDark = true
    vi.stubGlobal('localStorage', {
      get getItem(): never {
        throw new Error('blocked')
      },
    })
    expect(loadScript).not.toThrow()
    expect(root.dataset.theme).toBe('dark')
  })
})
