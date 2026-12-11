import { useCallback, useEffect, useState } from 'react'
import { type Connector, listConnectors } from './api'

/** Loads /connectors; returns the list, or the message to show on any failure. */
export async function connectorsOutcome(): Promise<{ connectors: Connector[] } | { message: string }> {
  try {
    return { connectors: await listConnectors() }
  } catch {
    return { message: "Couldn't load connectors." }
  }
}

/** The loaded connectors, fetched on mount. `connectors` is null until loaded. */
export function useConnectors() {
  const [connectors, setConnectors] = useState<Connector[] | null>(null)
  const [message, setMessage] = useState('')
  const [version, setVersion] = useState(0)
  const retry = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let stale = false
    connectorsOutcome().then((outcome) => {
      if (stale) return
      if ('connectors' in outcome) {
        setConnectors(outcome.connectors)
        setMessage('')
      } else setMessage(outcome.message)
    })
    return () => {
      stale = true
    }
  }, [version])

  return { connectors, message, retry }
}
