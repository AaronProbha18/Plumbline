import type { SaveResult } from './api'

/** The inline message for a create or rename outcome; '' when it was saved. */
export function saveMessage(result: SaveResult): string {
  if (result.kind === 'duplicate') return 'A collection with this name already exists.'
  if (result.kind === 'invalid') return 'The name must be 1 to 100 characters.'
  if (result.kind === 'not-found') return 'That collection no longer exists.'
  return ''
}

export const SAVE_FAILURE = "Couldn't save the collection. Try again."
export const DELETE_FAILURE = "Couldn't delete the collection. Try again."
