import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { RefundProgressTracker } from '../components/RefundProgressTracker'

describe('RefundProgressTracker Component', () => {
  it('renders active progress steps for processed refund', () => {
    render(<RefundProgressTracker status="processed" amount={2499.0} date="2026-11-20T10:00:00Z" />)

    expect(screen.getByText('Refund Progress Tracker')).toBeInTheDocument()
    expect(screen.getByText('₹2499.00 - PROCESSED')).toBeInTheDocument()
    expect(screen.getByText('Refund Requested')).toBeInTheDocument()
    expect(screen.getByText('Settlement & Payout')).toBeInTheDocument()
    expect(screen.getByText('Credited to original payment method')).toBeInTheDocument()
  })

  it('renders declined state appropriately when refund is rejected', () => {
    render(<RefundProgressTracker status="rejected" amount={1800.0} />)

    expect(screen.getByText('Refund Declined')).toBeInTheDocument()
    expect(screen.getByText('Outside return policy or declined')).toBeInTheDocument()
  })
})
