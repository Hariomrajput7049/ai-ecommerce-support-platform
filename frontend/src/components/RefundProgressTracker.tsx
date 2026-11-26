import React from 'react'
import { CheckCircle2, Clock, AlertCircle, XCircle } from 'lucide-react'
import { RefundStatus } from '../types'

interface TrackerProps {
  status: RefundStatus | string
  amount: number
  date?: string
}

export const RefundProgressTracker: React.FC<TrackerProps> = ({ status, amount, date }) => {
  const isRejected = status === 'rejected'
  const isPending = status === 'pending'
  const isApproved = status === 'approved'
  const isProcessed = status === 'processed'

  const steps = [
    {
      title: 'Refund Requested',
      description: `Amount: ₹${amount.toLocaleString('en-IN')}`,
      completed: true,
      current: false,
    },
    {
      title: 'Policy & Security Verification',
      description: isPending ? 'Review in progress' : 'Verification complete',
      completed: isApproved || isProcessed,
      current: isPending,
    },
    {
      title: isRejected ? 'Refund Declined' : 'Settlement & Payout',
      description: isRejected
        ? 'Outside return policy or declined'
        : isProcessed
        ? 'Credited to original payment method'
        : 'Awaiting settlement',
      completed: isProcessed,
      current: isApproved || isRejected,
      error: isRejected,
    },
  ]

  return (
    <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm">
      <div className="flex items-center justify-between pb-4 border-b border-gray-100">
        <div>
          <h4 className="text-sm font-semibold text-gray-900">Refund Progress Tracker</h4>
          {date && <p className="text-xs text-gray-500 mt-0.5">Initiated on {new Date(date).toLocaleDateString()}</p>}
        </div>
        <span className={`text-xs px-2.5 py-1 rounded-full font-medium ${
          isProcessed
            ? 'bg-emerald-100 text-emerald-800'
            : isRejected
            ? 'bg-rose-100 text-rose-800'
            : 'bg-amber-100 text-amber-800'
        }`}>
          ₹{amount.toFixed(2)} - {status.toUpperCase()}
        </span>
      </div>

      <div className="mt-6">
        <div className="relative">
          {/* Connector line */}
          <div className="absolute top-4 left-4 right-4 h-0.5 bg-gray-200 -z-0" />

          <div className="flex justify-between items-start relative z-10">
            {steps.map((step, idx) => {
              let Icon = Clock
              let circleBg = 'bg-gray-100 text-gray-400 border-gray-300'

              if (step.error) {
                Icon = XCircle
                circleBg = 'bg-rose-600 text-white border-rose-600 ring-4 ring-rose-100'
              } else if (step.completed) {
                Icon = CheckCircle2
                circleBg = 'bg-emerald-600 text-white border-emerald-600'
              } else if (step.current) {
                Icon = Clock
                circleBg = 'bg-sky-600 text-white border-sky-600 ring-4 ring-sky-100'
              }

              return (
                <div key={idx} className="flex flex-col items-center text-center max-w-[120px]">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center border-2 bg-white ${circleBg}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <p className="mt-2 text-xs font-semibold text-gray-900">{step.title}</p>
                  <p className="text-[11px] text-gray-500 mt-0.5 leading-tight">{step.description}</p>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
