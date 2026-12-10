// @vitest-environment jsdom
// The "Timing and hand-off", "Open and close" and "Touch" scenarios of the app-shell spec's Tooltips requirement.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TooltipIconButton } from '@/components/assistant-ui/elements/tooltip-icon-button'
import { TooltipProvider } from './tooltip'

beforeEach(() => {
  // jsdom has no ResizeObserver, which Base UI's positioning needs.
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  // Two neighbouring triggers under the one root provider, as in the app.
  render(
    <TooltipProvider>
      <TooltipIconButton tooltip="First" />
      <TooltipIconButton tooltip="Second" />
    </TooltipProvider>,
  )
  // After render: Testing Library's async helpers hang on fake timers, so these tests use fireEvent and act only.
  vi.useFakeTimers()
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const first = () => screen.getByRole('button', { name: 'First' })
const second = () => screen.getByRole('button', { name: 'Second' })
// The popup only: the sr-only copy inside the button has the same words.
const popup = (text: string) => document.querySelector('[data-slot="tooltip-content"]')?.textContent === text
// A mouse pointer entering and moving over an element, and leaving it.
const hover = (el: HTMLElement, pointerType = 'mouse') =>
  act(() => {
    fireEvent.pointerEnter(el, { pointerType })
    fireEvent.mouseEnter(el)
    fireEvent.pointerMove(el, { pointerType })
    fireEvent.mouseMove(el)
  })
const unhover = (el: HTMLElement) =>
  act(() => {
    fireEvent.pointerLeave(el, { pointerType: 'mouse' })
    fireEvent.mouseLeave(el)
  })
const wait = (ms: number) => act(() => void vi.advanceTimersByTime(ms))

describe('timing and hand-off', () => {
  it('opens after 500 ms on a first hover, not before', () => {
    hover(first())
    wait(499)
    expect(popup('First')).toBe(false)
    wait(1)
    expect(popup('First')).toBe(true)
  })

  it('opens a neighbouring trigger with no delay while one is open', () => {
    hover(first())
    wait(500)
    expect(popup('First')).toBe(true)

    hover(second())
    expect(popup('Second')).toBe(true)
  })
})

describe('open and close', () => {
  it('opens on keyboard focus, and closes on Esc', () => {
    act(() => first().focus())
    wait(0)
    expect(popup('First')).toBe(true)

    act(() => void fireEvent.keyDown(first(), { key: 'Escape' }))
    wait(0)
    expect(popup('First')).toBe(false)
  })

  it('closes on blur', () => {
    act(() => first().focus())
    wait(0)
    expect(popup('First')).toBe(true)

    act(() => second().focus())
    wait(0)
    expect(popup('First')).toBe(false)
  })

  it('closes when the pointer leaves', () => {
    hover(first())
    wait(500)
    expect(popup('First')).toBe(true)

    unhover(first())
    wait(0)
    expect(popup('First')).toBe(false)
  })
})

describe('touch', () => {
  it('opens no tooltip when a trigger is tapped', () => {
    hover(first(), 'touch')
    act(() => {
      fireEvent.pointerDown(first(), { pointerType: 'touch' })
      fireEvent.pointerUp(first(), { pointerType: 'touch' })
      fireEvent.click(first())
    })
    wait(1000)
    expect(document.querySelector('[data-slot="tooltip-content"]')).toBeNull()
  })
})
