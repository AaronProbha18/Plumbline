// @vitest-environment jsdom
/// <reference types="node" />
// The "Theme switch" scenarios of the app-shell spec. They run the inline script from index.html.
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ThemeToggle } from './ThemeToggle'

const html = readFileSync(join(import.meta.dirname, '../../index.html'), 'utf-8')
const inline = /<script>([\s\S]*?)<\/script>/.exec(html)?.[1] ?? ''
const root = document.documentElement

let osDark = false
let onOsChange: (() => void) | undefined
// oxlint-disable-next-line no-eval -- the script under test is a plain classic script, not a module
const loadScript = () => (0, eval)(inline)
const store = (initial: Record<string, string> = {}) => {
  const data = new Map(Object.entries(initial))
  return {
    data,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  }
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

const KEY = 'plumbline.theme'
const sw = () => screen.getByRole('switch', { name: 'Dark theme' })

describe('theme switch', () => {
  it('reads checked when the theme is dark and unchecked when it is light', () => {
    osDark = true
    loadScript()
    render(<ThemeToggle />)
    expect(sw().getAttribute('aria-checked')).toBe('true')

    cleanup()
    osDark = false
    loadScript()
    render(<ThemeToggle />)
    expect(sw().getAttribute('aria-checked')).toBe('false')
  })

  it('follows the OS while no theme is stored, including a change while open', async () => {
    osDark = true
    loadScript()
    render(<ThemeToggle />)
    expect(sw().getAttribute('aria-checked')).toBe('true')

    osDark = false
    act(() => onOsChange?.())
    await waitFor(() => expect(sw().getAttribute('aria-checked')).toBe('false'))
  })

  it('stores the theme when it moves away from the OS, removes the key when it moves back, and follows the OS again', async () => {
    const local = store()
    vi.stubGlobal('localStorage', local)
    loadScript()
    render(<ThemeToggle />)

    await userEvent.click(sw())
    expect(root.dataset.theme).toBe('dark')
    expect(local.data.get(KEY)).toBe('dark')
    expect(sw().getAttribute('aria-checked')).toBe('true')

    osDark = false // pinned: the OS is not followed
    act(() => onOsChange?.())
    expect(root.dataset.theme).toBe('dark')

    await userEvent.click(sw())
    expect(root.dataset.theme).toBe('light')
    expect(local.data.has(KEY)).toBe(false)
    expect(sw().getAttribute('aria-checked')).toBe('false')

    osDark = true // unpinned again
    act(() => onOsChange?.())
    await waitFor(() => expect(sw().getAttribute('aria-checked')).toBe('true'))
  })

  it('shows the stored theme after a reload', async () => {
    const local = store()
    vi.stubGlobal('localStorage', local)
    loadScript()
    render(<ThemeToggle />)
    await userEvent.click(sw())

    delete root.dataset.theme
    delete root.dataset.themePinned
    osDark = true
    vi.stubGlobal('localStorage', store({ [KEY]: 'light' }))
    loadScript()
    expect(root.dataset.theme).toBe('light')
  })

  it('still toggles for the session when storage is blocked, and nothing errors', async () => {
    const blocked = () => {
      throw new Error('blocked')
    }
    vi.stubGlobal('localStorage', { getItem: blocked, setItem: blocked, removeItem: blocked })
    loadScript()
    render(<ThemeToggle />)

    await userEvent.click(sw())
    expect(root.dataset.theme).toBe('dark')
    osDark = false
    act(() => onOsChange?.()) // pinned for the session: the OS change does not move it
    expect(root.dataset.theme).toBe('dark')

    await userEvent.click(sw())
    expect(root.dataset.theme).toBe('light')
  })

  it('toggles with Space and with Enter', async () => {
    loadScript()
    render(<ThemeToggle />)
    sw().focus()

    await userEvent.keyboard(' ')
    expect(sw().getAttribute('aria-checked')).toBe('true')
    await userEvent.keyboard('{Enter}')
    expect(sw().getAttribute('aria-checked')).toBe('false')
  })

  it('slides the knob over 150ms and not at all under reduced motion', () => {
    loadScript()
    render(<ThemeToggle />)
    const knob = sw().querySelector('span')?.className ?? ''

    expect(knob).toContain('transition-transform')
    expect(knob).toContain('duration-150')
    expect(knob).toContain('motion-reduce:transition-none')
  })

  it('keeps its accessible name when the tooltip opens, and the tooltip names the action', async () => {
    loadScript()
    render(<ThemeToggle />)
    expect(sw().hasAttribute('title')).toBe(false)

    await userEvent.hover(sw())
    expect(await screen.findByText('Switch to dark theme')).toBeDefined()
    expect(sw().getAttribute('aria-label')).toBe('Dark theme')
    expect(screen.getAllByRole('switch', { name: 'Dark theme' })).toHaveLength(1)

    await userEvent.click(sw())
    await userEvent.unhover(sw())
    await userEvent.hover(sw())
    expect(await screen.findByText('Switch to light theme')).toBeDefined()
    expect(sw().getAttribute('aria-label')).toBe('Dark theme')
  })

  it('hides its icons from assistive technology', () => {
    loadScript()
    render(<ThemeToggle />)
    expect([...sw().querySelectorAll('svg')].every((s) => s.getAttribute('aria-hidden') === 'true')).toBe(true)
  })
})
