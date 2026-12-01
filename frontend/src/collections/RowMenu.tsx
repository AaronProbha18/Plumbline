import { Menu } from '@base-ui/react/menu'
import { Button } from '@/components/ui/button'
import type { Collection } from './api'

type Props = {
  title: string
  collections: Collection[]
  /** Ids of the collections the document is in. */
  memberOf: string[]
  onToggle: (collection: Collection, member: boolean) => void
  onNew: () => void
}

const item =
  'flex cursor-default items-center gap-2 rounded-md px-3 py-1.5 text-sm outline-none data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground'

/** A row's Collections menu: a checkbox per collection and "New collection". Arrow keys, Space and Enter work (Base UI). */
export function RowMenu({ title, collections, memberOf, onToggle, onNew }: Props) {
  return (
    <Menu.Root>
      <Menu.Trigger render={<Button variant="ghost" size="icon-lg" aria-label={`Collections for ${title}`} />}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <circle cx="5" cy="12" r="1" />
          <circle cx="12" cy="12" r="1" />
          <circle cx="19" cy="12" r="1" />
        </svg>
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Positioner align="end" sideOffset={4}>
          <Menu.Popup className="min-w-48 rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg">
            <Menu.Group>
              <Menu.GroupLabel className="px-3 pt-1.5 pb-1 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase">
                Add to collections
              </Menu.GroupLabel>
              {collections.map((c) => (
                <Menu.CheckboxItem
                  key={c.id}
                  checked={memberOf.includes(c.id)}
                  onCheckedChange={(checked) => onToggle(c, checked)}
                  className={item}
                >
                  <Menu.CheckboxItemIndicator aria-hidden="true">✓</Menu.CheckboxItemIndicator>
                  {c.name}
                </Menu.CheckboxItem>
              ))}
            </Menu.Group>
            <Menu.Separator className="my-1 h-px bg-border" />
            <Menu.Item onClick={onNew} className={item}>
              New collection
            </Menu.Item>
          </Menu.Popup>
        </Menu.Positioner>
      </Menu.Portal>
    </Menu.Root>
  )
}
