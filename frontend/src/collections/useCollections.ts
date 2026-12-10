import { useCallback, useEffect, useMemo, useState } from 'react'
import { type Collection, listCollections } from './api'
import { useHeldCollections } from './held'

/** The list fetch as data: the collections, or null plus the message to show when it failed. */
export async function loadCollections(): Promise<{ collections: Collection[] | null; message: string }> {
  try {
    return { collections: await listCollections(), message: '' }
  } catch {
    return { collections: null, message: "Couldn't load collections. Try again." }
  }
}

/** The collections with their document counts: fetched on mount and after refresh(). One whose delete is held is left out. */
export function useCollections() {
  const [all, setCollections] = useState<Collection[]>([])
  const [message, setMessage] = useState('')
  const [loaded, setLoaded] = useState(false)
  const [version, setVersion] = useState(0)
  const held = useHeldCollections()
  const collections = useMemo(() => all.filter((c) => !held.has(c.id)), [all, held])
  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let stale = false
    loadCollections().then((result) => {
      if (stale) return
      if (result.collections) setCollections(result.collections)
      setMessage(result.message)
      setLoaded(true)
    })
    return () => {
      stale = true
    }
  }, [version])

  return { collections, loaded, message, refresh }
}
