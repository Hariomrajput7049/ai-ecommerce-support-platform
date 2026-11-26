import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ErrorMessage } from '../components/ErrorMessage'

describe('ErrorMessage Component', () => {
  it('renders useful error message and error code to the user', () => {
    render(
      <ErrorMessage
        title="Payment Failed"
        message="Simulated DB connection failure occurred."
        code="INTERNAL_SERVER_ERROR"
      />
    )

    expect(screen.getByRole('alert')).toBeInTheDocument()
    expect(screen.getByText('Payment Failed')).toBeInTheDocument()
    expect(screen.getByText('Simulated DB connection failure occurred.')).toBeInTheDocument()
    expect(screen.getByText(/INTERNAL_SERVER_ERROR/i)).toBeInTheDocument()
  })

  it('triggers onRetry callback when Try Again button is clicked', () => {
    const onRetryMock = vi.fn()
    render(
      <ErrorMessage
        message="API endpoint unreachable."
        onRetry={onRetryMock}
      />
    )

    const retryButton = screen.getByRole('button', { name: /try again/i })
    fireEvent.click(retryButton)
    expect(onRetryMock).toHaveBeenCalledTimes(1)
  })
})
