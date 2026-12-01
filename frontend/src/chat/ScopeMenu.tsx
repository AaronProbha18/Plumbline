import { Menu } from '@base-ui/react/menu'
import { CheckIcon, ChevronDownIcon, FolderIcon } from 'lucide-react'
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

/** What the chat searches: All documents, or the collections ticked. Unticking the last one returns to All documents. */
export function ScopeMenu({ collections, scope, onChange }: Props) {
  const total = collections.reduce((n, c) => n + c.document_count, 0) // ponytail: a document in two collections counts twice; the header has the true total
  const names = scope?.length ? scope.map((c) => c.name).join(', ') : 'All documents'
  const toggle = (c: Collection, on: boolean) => {
    const rest = (scope ?? []).filter((s) => s.id !== c.id)
    const next = on ? [...rest, { id: c.id, name: c.name }] : rest
    onChange(next.length ? next : null)
  }
  return (
    <Menu.Root>
      <Menu.Trigger
        render={<Button variant="outline" size="sm" aria-label={`Search scope: ${names}`} className="max-w-64 justify-start gap-2" />}
      >
        <FolderIcon aria-hidden="true" className="size-3.5" />
        <span className="truncate">{names}</span>
        <ChevronDownIcon aria-hidden="true" className="size-3.5" />
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Positioner align="start" sideOffset={4}>
          <Menu.Popup className="w-72 rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg">
            {/* "Selected collections" shows the state: ticking a collection selects it, and picking it with none ticked changes nothing. */}
            <Menu.RadioGroup value={scope?.length ? 'selected' : 'all'} onValueChange={(v) => v === 'all' && onChange(null)}>
              <Menu.RadioItem value="all" closeOnClick className={item}>
                <Menu.RadioItemIndicator aria-hidden="true">●</Menu.RadioItemIndicator>
                <span className="grow">All documents</span>
                <span className="text-xs text-muted-foreground">{total}</span>
              </Menu.RadioItem>
              <Menu.RadioItem value="selected" className={item}>
                <Menu.RadioItemIndicator aria-hidden="true">●</Menu.RadioItemIndicator>
                Selected collections
              </Menu.RadioItem>
            </Menu.RadioGroup>
            <div className="pl-6">
              {collections.map((c) => (
                <Menu.CheckboxItem
                  key={c.id}
                  checked={!!scope?.some((s) => s.id === c.id)}
                  onCheckedChange={(on) => toggle(c, on)}
                  className={item}
                >
                  <Menu.CheckboxItemIndicator aria-hidden="true">
                    <CheckIcon className="size-3.5" />
                  </Menu.CheckboxItemIndicator>
                  <span className="grow">{c.name}</span>
                  <span className="text-xs text-muted-foreground">{c.document_count}</span>
                </Menu.CheckboxItem>
              ))}
              {collections.length === 0 && <p className="px-3 py-1.5 text-sm text-muted-foreground">No collections yet</p>}
            </div>
            <p className="mx-3 mt-1.5 mb-1 text-xs text-muted-foreground">Applies to this chat. Unsorted documents are only searched with All documents.</p>
          </Menu.Popup>
        </Menu.Positioner>
      </Menu.Portal>
    </Menu.Root>
  )
}
