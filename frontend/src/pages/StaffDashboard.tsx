import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Ticket, TicketStatus, TicketPriority } from '../types'
import { StatusBadge } from '../components/StatusBadge'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import {
  Search,
  Filter,
  LifeBuoy,
  ArrowRight,
  ShieldAlert,
  Clock,
  RefreshCw
} from 'lucide-react'

export const StaffDashboard: React.FC = () => {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [priorityFilter, setPriorityFilter] = useState<string>('')
  const [categoryFilter, setCategoryFilter] = useState<string>('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)

  const fetchTickets = async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      if (searchQuery.trim()) params.append('q', searchQuery.trim())
      if (statusFilter) params.append('status', statusFilter)
      if (priorityFilter) params.append('priority', priorityFilter)
      if (categoryFilter) params.append('category', categoryFilter)

      const url = `/tickets${params.toString() ? `?${params.toString()}` : ''}`
      const data = await request<Ticket[]>(url)
      setTickets(data)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to fetch tickets.' })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTickets()
  }, [statusFilter, priorityFilter, categoryFilter])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    fetchTickets()
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-6 border-b border-gray-200 gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
            <LifeBuoy className="w-7 h-7 text-sky-600" />
            Support Staff Ticket Inbox
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Search, filter, review AI agent conversations, and manage ticket lifecycles.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/staff/escalations"
            className="inline-flex items-center gap-2 px-4 py-2 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-xl text-sm font-semibold transition shadow-xs"
          >
            <ShieldAlert className="w-4 h-4 text-rose-600" />
            Escalation Queue
          </Link>
          <button
            onClick={fetchTickets}
            className="p-2 border border-gray-200 rounded-xl text-gray-600 hover:bg-gray-50 transition"
            title="Refresh tickets"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {error && <ErrorMessage message={error.message} code={error.code} onRetry={fetchTickets} />}

      {/* Interactive Quick Status Filter Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'All Tickets', value: '', count: tickets.length, color: 'sky' },
          { label: 'In Progress', value: 'in_progress', count: tickets.filter(t => t.status === 'in_progress').length, color: 'amber' },
          { label: 'Escalated', value: 'escalated', count: tickets.filter(t => t.status === 'escalated').length, color: 'rose' },
          { label: 'Resolved', value: 'resolved', count: tickets.filter(t => t.status === 'resolved').length, color: 'emerald' },
        ].map((card) => {
          const active = statusFilter === card.value
          return (
            <button
              key={card.label}
              type="button"
              onClick={() => setStatusFilter(card.value)}
              className={`p-3.5 rounded-2xl border text-left transition-all ${
                active
                  ? 'bg-sky-50/80 border-sky-400 ring-1 ring-sky-400 shadow-sm'
                  : 'bg-white border-gray-200 hover:border-sky-200 hover:shadow-xs'
              }`}
            >
              <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                {card.label}
              </div>
              <div className="text-xl font-bold text-gray-900 mt-1">{card.count}</div>
            </button>
          )
        })}
      </div>

      {/* Search and Filters Bar */}
      <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm space-y-3">
        <form onSubmit={handleSearchSubmit} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search subject or description..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 bg-sky-600 text-white rounded-xl text-sm font-semibold hover:bg-sky-700 transition"
          >
            Search
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-gray-100 text-xs">
          <span className="font-semibold text-gray-500 flex items-center gap-1">
            <Filter className="w-3.5 h-3.5" /> Filters:
          </span>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2.5 py-1.5 border border-gray-200 rounded-lg bg-gray-50 font-medium"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="in_progress">In Progress</option>
            <option value="awaiting_customer">Awaiting Customer</option>
            <option value="escalated">Escalated</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
          </select>

          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="px-2.5 py-1.5 border border-gray-200 rounded-lg bg-gray-50 font-medium"
          >
            <option value="">All Priorities</option>
            <option value="urgent">Urgent</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-2.5 py-1.5 border border-gray-200 rounded-lg bg-gray-50 font-medium"
          >
            <option value="">All Categories</option>
            <option value="Electronics">Electronics</option>
            <option value="Clothing">Clothing</option>
            <option value="Books">Books</option>
            <option value="Home & Kitchen">Home & Kitchen</option>
          </select>

          {(searchQuery || statusFilter || priorityFilter || categoryFilter) && (
            <button
              onClick={() => {
                setSearchQuery('')
                setStatusFilter('')
                setPriorityFilter('')
                setCategoryFilter('')
              }}
              className="text-xs text-rose-600 hover:underline ml-auto font-medium"
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* Tickets List */}
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm overflow-hidden">
        {loading ? (
          <LoadingSpinner message="Filtering tickets..." />
        ) : tickets.length === 0 ? (
          <div className="text-center py-12 text-gray-500 text-sm">
            <LifeBuoy className="w-10 h-10 mx-auto text-gray-300 mb-2" />
            No tickets match your filters.
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {tickets.map((t) => (
              <div
                key={t.id}
                className="p-5 hover:bg-gray-50/80 transition flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="space-y-1.5 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-gray-900 text-sm">#{t.id}</span>
                    <span className="font-semibold text-gray-900 text-sm">{t.subject}</span>
                    <StatusBadge status={t.status} />
                    <StatusBadge status={t.priority} type="priority" />
                  </div>
                  <p className="text-xs text-gray-600 line-clamp-1">{t.description}</p>
                  <div className="flex items-center gap-3 text-xs text-gray-400">
                    <span>Customer #{t.customer_id}</span>
                    {t.order_id && <span>• Order #{t.order_id}</span>}
                    <span>• {t.category}</span>
                    <span>• {new Date(t.created_at).toLocaleString()}</span>
                  </div>
                </div>

                <Link
                  to={`/tickets/${t.id}`}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-gray-100 hover:bg-sky-600 hover:text-white text-gray-700 rounded-xl text-xs font-semibold transition self-start sm:self-auto"
                >
                  Manage & Chat
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
