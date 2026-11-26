import React from 'react'
import { TicketStatus, TicketPriority, RefundStatus, EscalationDecision } from '../types'

interface StatusBadgeProps {
  status: TicketStatus | TicketPriority | RefundStatus | EscalationDecision | string
  type?: 'status' | 'priority' | 'refund' | 'decision'
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, type = 'status' }) => {
  const getStyles = () => {
    switch (status) {
      // Ticket status
      case 'open':
        return 'bg-blue-100 text-blue-800 border-blue-200'
      case 'in_progress':
        return 'bg-amber-100 text-amber-800 border-amber-200'
      case 'awaiting_customer':
        return 'bg-purple-100 text-purple-800 border-purple-200'
      case 'escalated':
        return 'bg-rose-100 text-rose-800 border-rose-200'
      case 'resolved':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200'
      case 'closed':
        return 'bg-gray-100 text-gray-700 border-gray-200'

      // Priority
      case 'urgent':
        return 'bg-red-500 text-white font-bold'
      case 'high':
        return 'bg-orange-100 text-orange-800 border-orange-300'
      case 'medium':
        return 'bg-sky-100 text-sky-800 border-sky-200'
      case 'low':
        return 'bg-slate-100 text-slate-700 border-slate-200'

      // Refund status
      case 'pending':
        return 'bg-yellow-100 text-yellow-800 border-yellow-300'
      case 'approved':
        return 'bg-teal-100 text-teal-800 border-teal-300'
      case 'processed':
        return 'bg-emerald-600 text-white font-semibold'
      case 'rejected':
        return 'bg-rose-100 text-rose-800 border-rose-300'

      // Escalation decision
      case 'more_info_requested':
        return 'bg-purple-100 text-purple-800 border-purple-200'

      default:
        return 'bg-gray-100 text-gray-800 border-gray-200'
    }
  }

  const formatText = (txt: string) => {
    return txt.replace(/_/g, ' ').toUpperCase()
  }

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getStyles()}`}
    >
      {formatText(status)}
    </span>
  )
}
