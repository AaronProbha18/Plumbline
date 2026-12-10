import { useSyncExternalStore } from 'react'

let held: ReadonlySet<string> = new Set()
const listeners = new Set<() => void>()

/** Collections whose delete is held for Undo. Module state, because the Documents page and each chat's scope menu both list collections. */
export function setHeld(id: string, on: boolean): void {
  const next = new Set(held)
  if (on) next.add(id)
  else next.delete(id)
  held = next
  listeners.forEach((l) => l())
}

/** The held ids now, for code outside React and for tests. */
export const heldIds = (): ReadonlySet<string> => held

export const useHeldCollections = (): ReadonlySet<string> =>
  useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => held,
    () => held,
  )
