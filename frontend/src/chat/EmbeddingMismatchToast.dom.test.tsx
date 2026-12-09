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
