/// <reference types="node" /> // this test reads index.css from disk
import { describe, expect, it } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

// Guards the styling rules in docs/guides/frontend-development-guide.md §6.
const css = readFileSync(fileURLToPath(new URL('./index.css', import.meta.url)), 'utf-8')
const COLOUR = /#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|\boklch\(/

/**
 * Text-on-background pairs the stylesheet and the kit components use.
 * Semi-transparent backgrounds (e.g. `bg-muted/40`) are not measured: their
 * contrast depends on what is painted behind them.
 */
const PAIRS: [text: string, background: string][] = [
  ['--foreground', '--background'], // page text, Connectors page and cards, chat header title
  ['--foreground', '--muted'], // assistant messages, user bubble, current sidebar item, metric bar fill and 0.80 mark on their track
  ['--muted-foreground', '--background'], // secondary text, card extensions, run line, the first-run citation line and the chat header scope label
  ['--muted-foreground', '--muted'], // secondary text on muted surfaces
  ['--primary-foreground', '--primary'], // primary buttons, incl. Upload documents on the first-run screen
  ['--secondary-foreground', '--secondary'], // secondary buttons
  ['--accent-foreground', '--accent'], // hovered items
  ['--foreground', '--accent'], // a citation chip hovered: text-foreground on bg-accent
  ['--popover-foreground', '--popover'], // menus
  ['--muted-foreground', '--popover'], // the menu's "Add to collections" heading
  ['--background', '--foreground'], // the Undo toast
  ['--tooltip-foreground', '--tooltip'], // tooltips
  ['--foreground', '--card'], // the model name in the sidebar card
  ['--muted-foreground', '--card'], // the card's Model label
  ['--success', '--card'], // the card's Active status
  ['--destructive', '--card'], // the card's Unavailable status
  ['--destructive', '--background'], // errors, Below bar, not-current note
  ['--warning', '--warning-muted'], // the embedding model toast's title and icon
  ['--destructive', '--destructive-muted'], // danger text on its soft surface: the destructive button, the thread error, the error toast's icon
  ['--card-foreground', '--card'], // toast title and the info toast's icon
]

/** Non-text parts of the UI that must reach 3:1 (WCAG 1.4.11): field edges and the focus ring. */
const NON_TEXT: [part: string, background: string][] = [
  ['--input', '--background'], // field edge on the page
  ['--input', '--card'], // field edge on a surface
  ['--ring', '--background'], // focus ring on the page
]

function tokenBlocks(source: string): { light: string; dark: string; rest: string } {
  const light = /^:root\s*{([^}]*)}/m.exec(source)
  const dark = /:root\[data-theme="dark"\]\s*{([^}]*)}/.exec(source)
  if (!light || !dark) throw new Error('index.css must define :root tokens and a :root[data-theme="dark"] block')
  return { light: light[1], dark: dark[1], rest: source.replace(light[0], '').replace(dark[0], '') }
}

/** A colour as gamma-encoded sRGB, each channel 0..1, which is how a browser blends and how WCAG measures. */
type Rgb = [number, number, number]

/** OKLCH -> sRGB via OKLab -> linear sRGB (Ottosson), clamped to the gamut. */
function oklch([L, C, H]: [number, number, number]): Rgb {
  const a = C * Math.cos((H * Math.PI) / 180)
  const b = C * Math.sin((H * Math.PI) / 180)
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3
  const clamp = (x: number) => Math.min(1, Math.max(0, x))
  return [
    toGamma(clamp(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s)),
    toGamma(clamp(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s)),
    toGamma(clamp(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s)),
  ]
}

const hex = (h: string): Rgb => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as Rgb

/** `--name: oklch(L C H)` or `--name: #rrggbb`. Tokens with alpha are skipped: see PAIRS. */
function tokens(block: string): Record<string, Rgb> {
  const fromOklch = [...block.matchAll(/(--[\w-]+):\s*oklch\(([\d.]+)\s+([\d.]+)\s+([\d.]+)\)/g)].map(
    (m) => [m[1], oklch([Number(m[2]), Number(m[3]), Number(m[4])])] as const,
  )
  const fromHex = [...block.matchAll(/(--[\w-]+):\s*(#[0-9a-fA-F]{6})\b/g)].map((m) => [m[1], hex(m[2])] as const)
  return Object.fromEntries([...fromOklch, ...fromHex])
}

const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const toGamma = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)

/** WCAG relative luminance. */
export function luminance(rgb: Rgb): number {
  const [r, g, b] = rgb.map(toLinear)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/** `color` at `alpha` painted over `backdrop`. Browsers blend in gamma-encoded sRGB, so this does too. */
function over(color: Rgb, alpha: number, backdrop: Rgb): Rgb {
  return color.map((c, i) => c * alpha + backdrop[i] * (1 - alpha)) as Rgb
}

/**
 * Text drawn on a translucent `bg-destructive/<alpha>` surface, per scheme. Each sits over the page or a card.
 * button.tsx destructive: opaque --destructive-muted (a PAIRS entry) with hover /20; the thread error: /10 (light), dark: /5;
 * the Unanswered Dismiss button's hover: /5 under its foreground text.
 */
const DESTRUCTIVE_SURFACES = {
  light: [
    ['--destructive', 0.1],
    ['--destructive', 0.2],
    ['--foreground', 0.05],
  ],
  dark: [
    ['--destructive', 0.2],
    ['--destructive', 0.05],
    ['--foreground', 0.05],
  ],
} as const

export function contrast(a: Rgb, b: Rgb): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

describe('design tokens', () => {
  const { light, dark, rest } = tokenBlocks(css)

  it('has no colour literals outside the two token blocks', () => {
    const stray = rest.split('\n').filter((line) => COLOUR.test(line.replace(/\/\*.*?\*\//g, '')))
    expect(stray).toEqual([])
  })

  it('measures every text colour the collections panel, chips and menus use', () => {
    const files = ['collections/CollectionsPanel.tsx', 'collections/CollectionActions.tsx', 'collections/NewCollectionDialog.tsx', 'collections/RowMenu.tsx', 'documents/DocumentList.tsx', 'documents/DocumentsPage.tsx']
    const colours = new Set(
      files.flatMap((f) => [...readFileSync(fileURLToPath(new URL(f, import.meta.url)), 'utf-8').matchAll(/\btext-([a-z-]+)\b/g)].map((m) => m[1])),
    )
    for (const c of [...colours].filter((c) => !/^(xs|sm|base|lg|xl|start|end|center|\d+xl|display|title|heading|lead|body|small|caption)$/.test(c)))
      expect(PAIRS.map(([t]) => t), `text-${c} is not measured`).toContain(`--${c}`)
    // active panel item and chips (foreground or muted-foreground on muted), menu item hover, menu, errors
    for (const pair of [['--foreground', '--muted'], ['--muted-foreground', '--muted'], ['--accent-foreground', '--accent'], ['--popover-foreground', '--popover'], ['--muted-foreground', '--popover'], ['--destructive', '--background']])
      expect(PAIRS).toContainEqual(pair)
  })

  it.each([
    ['light', light],
    ['dark', dark],
  ])('meets WCAG AA (4.5:1) for every text/background pair in %s mode', (_, block) => {
    const t = tokens(block)
    for (const [fg, bg] of PAIRS) {
      expect(t[fg], `${fg} missing`).toBeDefined()
      expect(t[bg], `${bg} missing`).toBeDefined()
      expect(contrast(t[fg], t[bg]), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5)
    }
  })

  it('measures every text colour the chat header uses, on the background it sits on', () => {
    const source = readFileSync(fileURLToPath(new URL('./chat/ChatHeader.tsx', import.meta.url)), 'utf-8')
    const colours = [...source.matchAll(/\btext-([a-z-]+)\b/g)].map((m) => m[1]).filter((c) => !/^(xs|sm|base|lg|xl|\d+xl|display|title|heading|lead|body|small|caption)$/.test(c))

    expect(colours.length).toBeGreaterThan(0)
    // text-background would be the tooltip's text on bg-foreground (the pair is measured)
    for (const c of colours) expect(PAIRS, `text-${c} is not measured`).toContainEqual(c === 'background' ? ['--background', '--foreground'] : [`--${c}`, '--background'])
  })

  it('measures every text colour the Settings page uses, on the background it sits on', () => {
    const source = ['./settings/SettingsPage.tsx', './settings/DeleteEverything.tsx']
      .map((f) => readFileSync(fileURLToPath(new URL(f, import.meta.url)), 'utf-8'))
      .join('\n')
    const colours = [...source.matchAll(/\btext-([a-z-]+)\b/g)].map((m) => m[1]).filter((c) => !/^(xs|sm|base|lg|xl|\d+xl|display|title|heading|lead|body|small|caption)$/.test(c))

    expect(colours.length).toBeGreaterThan(0)
    for (const c of colours) expect(PAIRS, `text-${c} is not measured`).toContainEqual([`--${c}`, '--background'])
  })

  it('measures every text colour the Unanswered page uses, and the pairs its buttons use', () => {
    const source = readFileSync(fileURLToPath(new URL('./unanswered/UnansweredPage.tsx', import.meta.url)), 'utf-8')
    const colours = [...source.matchAll(/\btext-([a-z-]+)\b/g)].map((m) => m[1]).filter((c) => !/^(xs|sm|base|lg|xl|\[.*|\d+xl|display|title|heading|lead|body|small|caption)$/.test(c))

    expect(colours.length).toBeGreaterThan(0)
    // text-background is the tooltip's text on bg-foreground (the pair is measured); the date range select's popup text sits on --popover, its highlighted item on --accent
    const on: Record<string, string> = { 'popover-foreground': '--popover', 'accent-foreground': '--accent' }
    for (const c of colours) expect(PAIRS, `text-${c} is not measured`).toContainEqual(c === 'background' ? ['--background', '--foreground'] : [`--${c}`, on[c] ?? '--background'])
    // Dismiss question (default), Dismiss and Restore (outline), Cancel (ghost, hover)
    for (const pair of [['--primary-foreground', '--primary'], ['--foreground', '--background'], ['--foreground', '--muted']])
      expect(PAIRS).toContainEqual(pair)
  })

  it('measures every text colour the toasts use, on the surface each sits on', () => {
    const source = readFileSync(fileURLToPath(new URL('./toast/Toaster.tsx', import.meta.url)), 'utf-8')
    const colours = [...source.matchAll(/(?<![\w-])text-([a-z-]+)\b/g)].map((m) => m[1]).filter((c) => !/^(xs|sm|base|lg|xl|small|caption)$/.test(c))
    // title and info icon, detail, success icon, warning chip, error chip, mono line, primary action
    const surface: Record<string, string> = { 'card-foreground': 'card', 'muted-foreground': 'card', success: 'card', warning: 'warning-muted', destructive: 'destructive-muted', foreground: 'muted', 'primary-foreground': 'primary' }

    expect(colours.length).toBeGreaterThan(0)
    for (const c of new Set(colours)) expect(PAIRS, `text-${c} is not measured`).toContainEqual([`--${c}`, `--${surface[c]}`])
  })

  it.each([
    ['light', light],
    ['dark', dark],
  ])('keeps the focus ring at 3:1 against the background in %s mode', (_, block) => {
    const t = tokens(block)
    expect(contrast(t['--ring'], t['--background'])).toBeGreaterThanOrEqual(3)
  })

  it.each([
    ['light', light],
    ['dark', dark],
  ])('meets 3:1 for every non-text part (field edge, focus ring) in %s mode', (_, block) => {
    const t = tokens(block)
    const below = NON_TEXT.map(([part, bg]) => `${part} on ${bg}: ${t[part] && t[bg] ? contrast(t[part], t[bg]).toFixed(2) : 'missing'}`).filter(
      (line) => !(Number(line.split(': ')[1]) >= 3),
    )
    expect(below).toEqual([])
  })

  it.each([
    ['light', light],
    ['dark', dark],
  ] as const)('meets 4.5:1 for text on every translucent danger surface in %s mode', (scheme, block) => {
    const t = tokens(block)
    const below = DESTRUCTIVE_SURFACES[scheme].flatMap(([text, alpha]) =>
      ['--background', '--card'].map((bg) => ({ line: `${text} on destructive/${alpha * 100} over ${bg}`, ratio: contrast(t[text], over(t['--destructive'], alpha, t[bg])) })),
    )
    expect(below.filter((b) => b.ratio < 4.5).map((b) => `${b.line}: ${b.ratio.toFixed(2)}`)).toEqual([])
  })

  it.each([
    ['light', light],
    ['dark', dark],
  ] as const)('keeps the destructive button text at 4.5:1 resting and on hover in %s mode', (_, block) => {
    const source = readFileSync(fileURLToPath(new URL('./components/ui/button.tsx', import.meta.url)), 'utf-8')
    const variant = /destructive:\s*"([^"]*)"/.exec(source)?.[1] ?? ''
    // resting: the opaque soft surface; hover: destructive/20 over what the button sits on. No dark: surface variants.
    expect(variant).toMatch(/(?<![\w-])bg-destructive-muted\b/)
    expect(variant).toMatch(/(?<![\w:-])hover:bg-destructive\/20\b/)
    expect(variant).not.toMatch(/(?<![\w-])dark:(hover:)?bg-destructive/)

    const t = tokens(block)
    expect(contrast(t['--destructive'], t['--destructive-muted'])).toBeGreaterThanOrEqual(4.5)
    for (const bg of ['--background', '--card'])
      expect(contrast(t['--destructive'], over(t['--destructive'], 0.2, t[bg])), `hover over ${bg}`).toBeGreaterThanOrEqual(4.5)
  })
  it('lists every bg-destructive/<n> surface in src, so none goes unmeasured', () => {
    const dir = fileURLToPath(new URL('.', import.meta.url))
    const files = (readdirSync(dir, { recursive: true }) as string[]).filter(
      (f) => /\.(tsx?|css)$/.test(f) && !/\.test\.tsx?$/.test(f),
    )
    const used = new Set(files.flatMap((f) => [...readFileSync(dir + f, 'utf-8').matchAll(/(?<![\w-])((?:dark:)?(?:hover:)?)bg-destructive\/(\d+)/g)].map((m) => `${m[1]}${m[2]}`)))
    expect([...used].sort()).toEqual(['10', 'dark:5', 'hover:20', 'hover:5'].sort())
  })

  it('uses no translucent focus ring anywhere in src', () => {
    const dir = fileURLToPath(new URL('.', import.meta.url))
    const files = (readdirSync(dir, { recursive: true }) as string[]).filter(
      (f) => /\.(tsx?|css)$/.test(f) && !/\.test\.tsx?$/.test(f),
    )
    const hits = files.filter((f) => /(outline-ring|ring-ring)\/\d+/.test(readFileSync(dir + f, 'utf-8')))
    expect(hits).toEqual([])
  })

  it('uses no pixel-sized text class anywhere in src: sizes come from the --text-* scale', () => {
    const dir = fileURLToPath(new URL('.', import.meta.url))
    const files = (readdirSync(dir, { recursive: true }) as string[]).filter(
      (f) => /\.(tsx?|css)$/.test(f) && !/\.test\.tsx?$/.test(f),
    )
    const hits = files.filter((f) => /\btext-\[\d+px\]/.test(readFileSync(dir + f, 'utf-8')))
    expect(hits).toEqual([])
  })

  it('computes contrast like the WCAG formula', () => {
    expect(luminance([1, 1, 1])).toBeCloseTo(1, 5)
    expect(contrast([0, 0, 0], [1, 1, 1])).toBeCloseTo(21, 5)
    expect(contrast(hex('#767676'), hex('#ffffff'))).toBeCloseTo(4.54, 2)
    // the shadcn default this guard caught: light muted-foreground on muted
    expect(contrast(oklch([0.556, 0, 0]), oklch([0.97, 0, 0]))).toBeLessThan(4.5)
  })
})
