// @vitest-environment jsdom
import { useState } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

function Toggle() {
  const [on, setOn] = useState(false)
  return <button onClick={() => setOn(true)}>{on ? 'on' : 'off'}</button>
}

test('jsdom environment runs React with Testing Library', async () => {
  render(<Toggle />)
  await userEvent.click(screen.getByRole('button', { name: 'off' }))
  expect(screen.getByRole('button', { name: 'on' })).toBeTruthy()
  expect(typeof document).toBe('object')
})
