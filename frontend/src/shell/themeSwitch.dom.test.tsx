// @vitest-environment jsdom
/// <reference types="node" />
// The "Theme switch" scenarios of the app-shell spec. The load-time ones run the inline script from index.html.
import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Sidebar } from './Sidebar'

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
const sidebar = () => (
  <Sidebar page="chat" documentCount={0} unansweredCount={0} collapsed={false} onNewChat={() => {}} />
)
const control = (choice: string) => screen.getByRole('button', { name: `Theme: ${choice}` })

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
  delete root.dataset.themeChoice
})

describe('inline script in index.html', () => {
  it('shows the OS scheme when nothing is stored, and follows an OS change while the choice is system', () => {
    osDark = true
    loadScript()
    expect(root.dataset.theme).toBe('dark')

    osDark = false
    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('light')
  })

  it('applies a stored choice over the OS scheme', () => {
    osDark = true
    vi.stubGlobal('localStorage', store({ 'plumbline.theme': 'light' }))
    loadScript()
    expect(root.dataset.theme).toBe('light')

    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('light')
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

describe('theme control', () => {
  it('cycles system, light, dark, stores the choice and shows it again after a reload', async () => {
    osDark = true
    loadScript()
    render(sidebar())

    await userEvent.click(control('System'))
    expect(root.dataset.theme).toBe('light')
    await userEvent.click(control('Light'))
    expect(root.dataset.theme).toBe('dark')
    expect(control('Dark')).toBeDefined()
    expect(localStorage.getItem('plumbline.theme')).toBe('dark')

    delete root.dataset.theme
    delete root.dataset.themeChoice
    osDark = false
    loadScript()
    expect(root.dataset.theme).toBe('dark')
  })

  it('still changes the theme for the session when storage is blocked', async () => {
    osDark = true
    const blocked = () => {
      throw new Error('blocked')
    }
    vi.stubGlobal('localStorage', { getItem: blocked, setItem: blocked })
    loadScript()
    render(sidebar())

    await userEvent.click(control('System'))
    expect(root.dataset.theme).toBe('light')
    expect(control('Light')).toBeDefined()

    // an OS change no longer moves the theme: the session's choice is light
    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('light')
  })
})
