import { Menu } from '@base-ui/react/menu'
import { CheckIcon, ChevronDownIcon, FolderIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { WithTooltip } from '@/components/ui/tooltip'
import type { Collection } from '../collections/api'
import type { Scope } from './adapter'

type Props = {
  collections: Collection[]
  /** Every document, the same count as the chat header. */
  totalDocuments: number
  scope: Scope
  onChange: (scope: Scope) => void
}

const item =
  'flex cursor-default items-center gap-2 rounded-md px-3 py-1.5 text-sm outline-none data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground'

/** What the chat searches: All documents, or the collections ticked. Below `sm` the trigger is its icon alone; the accessible name is the same. Unticking the last one returns to All documents. */
export function ScopeMenu({ collections, totalDocuments, scope, onChange }: Props) {
  const names = scope?.length ? scope.map((c) => c.name).join(', ') : 'All documents'
  const toggle = (c: Collection, on: boolean) => {
    const rest = (scope ?? []).filter((s) => s.id !== c.id)
    const next = on ? [...rest, { id: c.id, name: c.name }] : rest
    onChange(next.length ? next : null)
  }
  return (
    <Menu.Root>
      <WithTooltip label={`Search scope: ${names}`}>
        <Menu.Trigger
          render={<Button variant="outline" size="sm" aria-label={`Search scope: ${names}`} className="w-7 px-0 sm:w-auto sm:max-w-64 sm:justify-start sm:gap-2 sm:px-2.5" />}
        >
          <FolderIcon aria-hidden="true" className="size-3.5" />
          <span className="hidden truncate sm:block">{names}</span>
          <ChevronDownIcon aria-hidden="true" className="hidden size-3.5 sm:block" />
        </Menu.Trigger>
      </WithTooltip>
      <Menu.Portal>
        <Menu.Positioner align="start" sideOffset={4}>
          <Menu.Popup className="w-72 rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg">
            {/* "Selected collections" shows the state: ticking a collection selects it, and picking it with none ticked changes nothing. */}
            <Menu.RadioGroup value={scope?.length ? 'selected' : 'all'} onValueChange={(v) => v === 'all' && onChange(null)}>
              <Menu.RadioItem value="all" closeOnClick className={item}>
                <Menu.RadioItemIndicator aria-hidden="true">●</Menu.RadioItemIndicator>
                <span className="grow">All documents</span>
                <span className="text-xs text-muted-foreground">{totalDocuments}</span>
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
