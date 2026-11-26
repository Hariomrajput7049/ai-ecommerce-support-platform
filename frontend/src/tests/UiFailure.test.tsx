import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { CustomerDashboard } from '../pages/CustomerDashboard'
import * as client from '../api/client'

describe('Scenario 9: UI Error Handling on API/DB Failure', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('proves the UI displays a useful error message when the backend API/DB fails', async () => {
    // Mock the API request to simulate a 500 DB failure from the backend
    vi.spyOn(client, 'request').mockRejectedValue(
      new client.ApiException(500, 'INTERNAL_SERVER_ERROR', 'Database connection timed out while querying orders.')
    )

    render(
      <BrowserRouter>
        <CustomerDashboard />
      </BrowserRouter>
    )

    // Wait for the UI to transition from loading to showing the error alert
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    // Assert that the customer is presented with the clear error message and code
    expect(
      screen.getByText('Database connection timed out while querying orders.')
    ).toBeInTheDocument()
    expect(screen.getByText(/INTERNAL_SERVER_ERROR/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument()
  })
})
