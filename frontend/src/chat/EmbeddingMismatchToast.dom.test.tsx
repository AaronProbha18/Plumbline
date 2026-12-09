// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { EmbeddingMismatchToast } from './EmbeddingMismatchToast'

afterEach(cleanup)

test('Dismiss calls onDismiss', async () => {
  const onDismiss = vi.fn()
  render(<EmbeddingMismatchToast indexed={['a']} configured="b" onDismiss={onDismiss} />)

  await userEvent.setup().click(screen.getByRole('button', { name: 'Dismiss' }))

  expect(onDismiss).toHaveBeenCalledOnce()
})

test('Details shows both fixes and the x / x:latest hint only when the ids differ that way', async () => {
  const user = userEvent.setup()
  render(<EmbeddingMismatchToast indexed={['ollama:m']} configured="ollama:m:latest" onDismiss={() => {}} />)
  expect(screen.queryByText(/back to the indexed model and restart/)).toBeNull()

  await user.click(screen.getByRole('button', { name: 'Details' }))

  expect(screen.getByText(/back to the indexed model and restart/).textContent).toContain('delete the documents and upload them again')
  expect(screen.getByText(/written two ways/)).toBeTruthy()
  expect(screen.getByRole('link', { name: 'Go to Documents' }).getAttribute('href')).toBe('/app/documents')
})

test('no x / x:latest hint for unrelated ids', async () => {
  const user = userEvent.setup()
  render(<EmbeddingMismatchToast indexed={['ollama:m']} configured="ollama:other" onDismiss={() => {}} />)

  await user.click(screen.getByRole('button', { name: 'Details' }))

  expect(screen.queryByText(/written two ways/)).toBeNull()
})
