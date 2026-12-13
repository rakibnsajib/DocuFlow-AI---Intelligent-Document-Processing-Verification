import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import App from './DocuFlowApp'

vi.mock('axios', () => ({ default: { create: () => ({ get: vi.fn(async () => ({ data: [] })) }) } }))

describe('workspace', () => {
  it('renders upload and search controls', async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    render(<QueryClientProvider client={client}><App /></QueryClientProvider>)
    expect(screen.getByRole('heading', { name: 'Dashboard' })).toBeTruthy()
    expect(await screen.findByText('No matching documents')).toBeTruthy()
    window.scrollTo = vi.fn()
    fireEvent.click(screen.getByRole('button', { name: /^Documents$/ }))
    expect(await screen.findByLabelText('Search documents')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /^Upload$/ }))
    expect(screen.getByRole('dialog', { name: 'Upload documents' })).toBeTruthy()
  })
})
