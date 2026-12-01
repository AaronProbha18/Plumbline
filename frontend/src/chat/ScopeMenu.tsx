import { Menu } from '@base-ui/react/menu'
import { Button } from '@/components/ui/button'
import type { Collection } from '../collections/api'
import type { Scope } from './adapter'

type Props = {
  collections: Collection[]
  scope: Scope
  onChange: (scope: Scope) => void
}

const item =
  'flex cursor-default items-center gap-2 rounded-md px-3 py-1.5 text-sm outline-none data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground'
const label = 'px-3 pt-1.5 pb-1 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase'

/** What the chat searches: All documents, or the collections ticked. Unticking the last one returns to All documents. */
export function ScopeMenu({ collections, scope, onChange }: Props) {
  const names = scope?.length ? scope.map((c) => c.name).join(', ') : 'All documents'
  const toggle = (c: Collection, on: boolean) => {
    const rest = (scope ?? []).filter((s) => s.id !== c.id)
    const next = on ? [...rest, { id: c.id, name: c.name }] : rest
    onChange(next.length ? next : null)
  }
  return (
    <Menu.Root>
      <Menu.Trigger
        render={<Button variant="ghost" size="sm" aria-label={`Search scope: ${names}`} className="max-w-64 justify-start" />}
      >
        <span className="truncate">{names}</span>
        <span aria-hidden="true">▾</span>
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Positioner align="start" sideOffset={4}>
          <Menu.Popup className="min-w-52 rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg">
            <Menu.RadioGroup value={scope?.length ? 'selected' : 'all'} onValueChange={() => onChange(null)}>
              <Menu.RadioItem value="all" closeOnClick className={item}>
                <Menu.RadioItemIndicator aria-hidden="true">●</Menu.RadioItemIndicator>
                All documents
              </Menu.RadioItem>
            </Menu.RadioGroup>
            <Menu.Separator className="my-1 h-px bg-border" />
            <Menu.Group>
              <Menu.GroupLabel className={label}>Selected collections</Menu.GroupLabel>
              {collections.map((c) => (
                <Menu.CheckboxItem
                  key={c.id}
                  checked={!!scope?.some((s) => s.id === c.id)}
                  onCheckedChange={(on) => toggle(c, on)}
                  className={item}
                >
                  <Menu.CheckboxItemIndicator aria-hidden="true">✓</Menu.CheckboxItemIndicator>
                  {c.name}
                </Menu.CheckboxItem>
              ))}
              {collections.length === 0 && <p className="px-3 py-1.5 text-sm text-muted-foreground">No collections yet</p>}
            </Menu.Group>
          </Menu.Popup>
        </Menu.Positioner>
      </Menu.Portal>
    </Menu.Root>
  )
}
