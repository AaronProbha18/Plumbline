// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ChatPane } from './ChatPane'
import type { Scope } from './adapter'

const HR: Scope = [{ id: 'col_hr', name: 'HR Policies' }]

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

// Each /chat request gets the next reply; the bodies sent are collected.
function stubChat(...replies: string[]) {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }) // jsdom has none
  const bodies: any[] = []
  vi.stubGlobal('fetch', async (_url: string, init?: RequestInit) => {
    bodies.push(JSON.parse(String(init?.body)))
    return new Response(replies[bodies.length - 1])
  })
  return bodies
}

const abstain = 'event: abstain\ndata: {"message": "I can\'t answer that from HR Policies."}\n\nevent: done\ndata: {"answer_id": "ans_1"}\n\n'
const answer = 'event: delta\ndata: {"text": "Fourteen days."}\n\nevent: citations\ndata: {"citations": []}\n\nevent: done\ndata: {"answer_id": "ans_2"}\n\n'
const empty =
  'event: scope_empty\ndata: {"message": "The selected collections have no documents."}\n\nevent: done\ndata: {"answer_id": null, "conversation_id": null}\n\n'

async function ask(user: ReturnType<typeof userEvent.setup>, q: string) {
  await user.type(await screen.findByLabelText('Ask a question about your documents'), q)
  await user.click(screen.getByRole('button', { name: 'Send message' }))
}

test('a scoped answer says what was searched', async () => {
  stubChat(answer)
  const user = userEvent.setup()
  render(<ChatPane scope={HR} />)

  await ask(user, 'Leave?')

  expect(await screen.findByText('Searched: HR Policies')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Search all documents instead' })).toBeNull()
})

test('an unscoped answer has no Searched line', async () => {
  stubChat(answer)
  const user = userEvent.setup()
  render(<ChatPane />)

  await ask(user, 'Leave?')

  await screen.findByText('Fourteen days.')
  expect(screen.queryByText(/^Searched:/)).toBeNull()
})

test('a scoped refusal offers Search all documents instead, which re-asks with All documents and keeps the scope', async () => {
  const bodies = stubChat(abstain, answer, answer)
  const user = userEvent.setup()
  render(<ChatPane scope={HR} />)

  await ask(user, 'Parking?')
  expect(screen.queryByText('Added to Unanswered')).toBeNull() // the server skips scoped refusals
  await user.click(await screen.findByRole('button', { name: 'Search all documents instead' }))

  await screen.findByText('Fourteen days.')
  expect(bodies[0]).toMatchObject({ scope: ['col_hr'] })
  expect(bodies[1].messages.at(-1)).toEqual({ role: 'user', content: 'Parking?' })
  expect(bodies[1]).not.toHaveProperty('scope')
  expect(screen.getAllByText('Parking?')).toHaveLength(2) // a new turn
  expect(screen.getAllByText(/^Searched:/)).toHaveLength(1) // only the refusal; the new answer was asked with All documents

  await ask(user, 'Leave?') // the chat's scope is unchanged
  await vi.waitFor(() => expect(bodies).toHaveLength(3))
  expect(bodies[2]).toMatchObject({ scope: ['col_hr'] })
})

test('the empty-scope message offers All documents too', async () => {
  const bodies = stubChat(empty, answer)
  const user = userEvent.setup()
  render(<ChatPane scope={HR} />)

  await ask(user, 'Leave?')
  expect(await screen.findByText('The selected collections have no documents.')).toBeTruthy()
  expect(screen.queryByText(/^Searched:/)).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Search all documents instead' }))

  await screen.findByText('Fourteen days.')
  expect(bodies[1]).not.toHaveProperty('scope')
})
