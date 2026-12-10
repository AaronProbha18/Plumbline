import { cn } from '@/lib/utils'
import { describe, expect, it } from 'vitest'

const SIZES = ['display', 'title', 'heading', 'lead', 'body', 'small', 'caption']

describe('cn with the type scale', () => {
  it.each(SIZES)('keeps text-%s next to a text colour', (size) => {
    expect(cn(`text-${size} text-muted-foreground`).split(' ').sort()).toEqual([`text-${size}`, 'text-muted-foreground'].sort())
    expect(cn(`text-muted-foreground text-${size}`).split(' ').sort()).toEqual([`text-${size}`, 'text-muted-foreground'].sort())
  })

  it.each(SIZES)('keeps a text-%s base when an override adds a colour, and the reverse', (size) => {
    expect(cn(`text-${size}`, 'text-destructive').split(' ').sort()).toEqual([`text-${size}`, 'text-destructive'].sort())
    expect(cn('text-foreground', `text-${size}`).split(' ').sort()).toEqual([`text-${size}`, 'text-foreground'].sort())
  })

  it('still lets a later size replace an earlier one', () => {
    expect(cn('text-small', 'text-title')).toBe('text-title')
  })
})
