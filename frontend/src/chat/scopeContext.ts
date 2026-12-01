import { createContext } from 'react'
import type { Scope } from './adapter'

/** The chat's current scope, for the composer chip. `null` is All documents. */
export const ScopeContext = createContext<Scope>(null)
