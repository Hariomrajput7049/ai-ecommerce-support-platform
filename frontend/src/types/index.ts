export type UserRole = 'customer' | 'agent' | 'admin'

export type TicketStatus = 'open' | 'in_progress' | 'awaiting_customer' | 'escalated' | 'resolved' | 'closed'

export type TicketPriority = 'low' | 'medium' | 'high' | 'urgent'

export type RefundStatus = 'pending' | 'approved' | 'rejected' | 'processed'

export type EscalationDecision = 'pending' | 'approved' | 'rejected' | 'more_info_requested'

export type MessageSenderType = 'customer' | 'agent' | 'staff' | 'system'

export interface User {
  id: number
  name: string
  email: string
  role: UserRole
  created_at: string
}

export interface OrderItem {
  id: number
  order_id: number
  name: string
  category: string
  price: number
  qty: number
}

export interface Order {
  id: number
  customer_id: number
  status: string
  delivery_date: string | null
  total_amount: number
  created_at: string
  items: OrderItem[]
}

export interface Message {
  id: number
  ticket_id: number
  sender_type: MessageSenderType
  content: string
  created_at: string
}

export interface Ticket {
  id: number
  customer_id: number
  order_id: number | null
  subject: string
  description: string
  category: string
  status: TicketStatus
  priority: TicketPriority
  created_at: string
  customer?: User
  order?: Order
  messages?: Message[]
}

export interface Refund {
  id: number
  order_id: number
  ticket_id: number
  amount: number
  reason: string
  status: RefundStatus
  requested_by: number | null
  reviewed_by: number | null
  idempotency_key: string
  created_at: string
}

export interface Escalation {
  id: number
  ticket_id: number
  summary: string
  priority: TicketPriority
  assigned_to: number | null
  decision: EscalationDecision
  internal_note: string | null
  created_at: string
  updated_at: string
  ticket?: Ticket
  assignee?: User
}

export interface ApiError {
  code: string
  message: string
}
