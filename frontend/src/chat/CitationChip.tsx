/** A `[cN]` marker as a small numbered link to its source card. `title` and `locator` name the source: unused
 *  until #213's tooltip wraps the chip, which then shows "<title> · <locator>" from these props. */
export function CitationChip({ href, number }: { href: string; number: number; title: string; locator: string }) {
  return (
    <a
      href={href}
      aria-label={`Source ${number}`}
      onClick={(e) => {
        // not a navigation: the app routes by URL, so the hash must not change
        e.preventDefault()
        const card = document.getElementById(href.slice(1))
        if (!card) return
        if (card.getAttribute('aria-expanded') === 'false') card.click() // the card owns its open state
        card.focus({ preventScroll: true })
        card.scrollIntoView({ block: 'nearest' })
      }}
      className="mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-muted px-1.5 align-baseline text-caption font-medium text-foreground no-underline hover:bg-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      {number}
    </a>
  )
}
