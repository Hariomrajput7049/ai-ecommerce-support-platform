import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Order, Ticket, Refund } from '../types'
import { StatusBadge } from '../components/StatusBadge'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import {
  ShoppingBag,
  LifeBuoy,
  PlusCircle,
  ArrowRight,
  Package,
  Calendar,
  CheckCircle2,
  Clock,
  IndianRupee,
  Search,
  Sparkles
} from 'lucide-react'

export const CustomerDashboard: React.FC = () => {
  const [orders, setOrders] = useState<Order[]>([])
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [refunds, setRefunds] = useState<Refund[]>([])
  const [searchTerm, setSearchTerm] = useState('')
  const [showAddOrder, setShowAddOrder] = useState(false)
  const [newItemName, setNewItemName] = useState('')
  const [newItemCat, setNewItemCat] = useState('Books')
  const [newItemPrice, setNewItemPrice] = useState('450')
  const [creatingOrder, setCreatingOrder] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)

  const fetchData = async () => {
    setLoading(true)
    setError(null)
    try {
      const [ordersData, ticketsData, refundsData] = await Promise.all([
        request<Order[]>('/orders'),
        request<Ticket[]>('/tickets'),
        request<Refund[]>('/refunds'),
      ])
      setOrders(ordersData)
      setTickets(ticketsData)
      setRefunds(refundsData)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to load dashboard data. Please try again.' })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  const handleAddOrder = async (e: React.FormEvent) => {
    e.preventDefault()
    const price = parseFloat(newItemPrice)
    if (!newItemName.trim() || isNaN(price) || price <= 0) return
    setCreatingOrder(true)
    try {
      const created = await request<Order>('/orders', {
        method: 'POST',
        body: JSON.stringify({
          items: [{ name: newItemName.trim(), category: newItemCat, price, qty: 1 }],
          days_ago_delivered: 2,
          status: 'delivered',
        }),
      })
      setOrders((prev) => [created, ...prev])
      setNewItemName('')
      setShowAddOrder(false)
    } catch (err: any) {
      if (err instanceof ApiException) setError({ message: err.message, code: err.code })
    } finally {
      setCreatingOrder(false)
    }
  }

  if (loading) {
    return <LoadingSpinner message="Loading your dashboard..." />
  }

  const activeTicketsCount = tickets.filter((t) => !['resolved', 'closed'].includes(t.status)).length
  const resolvedTicketsCount = tickets.filter((t) => ['resolved', 'closed'].includes(t.status)).length
  const totalRefunded = refunds
    .filter((r) => r.status === 'processed' || r.status === 'approved')
    .reduce((sum, r) => sum + r.amount, 0)

  const q = searchTerm.trim().toLowerCase()
  const filteredOrders = q
    ? orders.filter(
        (o) =>
          String(o.id).includes(q) ||
          o.items.some((i) => i.name.toLowerCase().includes(q) || i.category.toLowerCase().includes(q))
      )
    : orders
  const filteredTickets = q
    ? tickets.filter(
        (t) =>
          String(t.id).includes(q) ||
          t.subject.toLowerCase().includes(q) ||
          t.category.toLowerCase().includes(q)
      )
    : tickets

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header with Quick Action */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-gray-200/80">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
            Customer Portal
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-sky-100 text-sky-700">
              AI Powered
            </span>
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Track orders, manage returns & refunds, or chat with our AI Support Assistant.
          </p>
        </div>
        <div className="flex items-center gap-2.5 self-start sm:self-auto">
          <Link
            to="/tickets/new"
            className="inline-flex items-center gap-2 bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-700 hover:to-indigo-700 text-white px-4 py-2.5 rounded-xl text-sm font-semibold shadow-sm hover:shadow transition-all"
          >
            <PlusCircle className="w-4 h-4" />
            Raise Support Ticket
          </Link>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white/90 backdrop-blur-xs rounded-2xl border border-gray-200/80 p-4 shadow-xs hover:shadow-md transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Orders</span>
            <div className="w-8 h-8 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center">
              <ShoppingBag className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-bold text-gray-900 mt-2">{orders.length}</p>
          <p className="text-[11px] text-gray-400 mt-0.5">Verified purchases</p>
        </div>

        <div className="bg-white/90 backdrop-blur-xs rounded-2xl border border-gray-200/80 p-4 shadow-xs hover:shadow-md transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Active Tickets</span>
            <div className="w-8 h-8 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
              <Clock className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-bold text-gray-900 mt-2">{activeTicketsCount}</p>
          <p className="text-[11px] text-gray-400 mt-0.5">In progress / escalated</p>
        </div>

        <div className="bg-white/90 backdrop-blur-xs rounded-2xl border border-gray-200/80 p-4 shadow-xs hover:shadow-md transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Resolved</span>
            <div className="w-8 h-8 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-bold text-gray-900 mt-2">{resolvedTicketsCount}</p>
          <p className="text-[11px] text-gray-400 mt-0.5">Completed requests</p>
        </div>

        <div className="bg-white/90 backdrop-blur-xs rounded-2xl border border-gray-200/80 p-4 shadow-xs hover:shadow-md transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Refunded</span>
            <div className="w-8 h-8 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <IndianRupee className="w-4 h-4" />
            </div>
          </div>
          <p className="text-2xl font-bold text-gray-900 mt-2">₹{totalRefunded.toLocaleString('en-IN')}</p>
          <p className="text-[11px] text-gray-400 mt-0.5">Credited / approved</p>
        </div>
      </div>

      {/* Live Search Bar */}
      <div className="relative">
        <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Quick filter orders or tickets by ID, item name, category, or subject..."
          className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm shadow-2xs focus:outline-none focus:ring-2 focus:ring-sky-500 transition"
        />
      </div>

      {error && <ErrorMessage message={error.message} code={error.code} onRetry={fetchData} />}

      {/* Grid: Orders & Tickets */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Orders Section */}
        <div className="bg-white rounded-2xl border border-gray-200/90 shadow-sm overflow-hidden flex flex-col">
          <div className="p-5 border-b border-gray-100 flex items-center justify-between">
            <h2 className="font-semibold text-gray-900 flex items-center gap-2">
              <ShoppingBag className="w-5 h-5 text-sky-600" />
              Recent Orders
            </h2>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setShowAddOrder(!showAddOrder)}
                className="text-xs font-semibold text-sky-700 bg-sky-50 hover:bg-sky-100 px-2.5 py-1 rounded-lg border border-sky-200 transition"
              >
                {showAddOrder ? 'Cancel' : '+ Add Order'}
              </button>
              <span className="text-xs bg-gray-100 text-gray-600 px-2.5 py-1 rounded-full font-medium">
                {filteredOrders.length} Orders
              </span>
            </div>
          </div>

          {showAddOrder && (
            <form onSubmit={handleAddOrder} className="p-4 bg-sky-50/50 border-b border-sky-100 space-y-2.5">
              <div className="text-xs font-semibold text-gray-700">Add Order to Your Account</div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <input
                  type="text"
                  required
                  value={newItemName}
                  onChange={(e) => setNewItemName(e.target.value)}
                  placeholder="Item name..."
                  className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
                <select
                  value={newItemCat}
                  onChange={(e) => setNewItemCat(e.target.value)}
                  className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-sky-500"
                >
                  <option value="Books">Books</option>
                  <option value="Electronics">Electronics</option>
                  <option value="Clothing">Clothing</option>
                  <option value="Home & Kitchen">Home & Kitchen</option>
                </select>
                <div className="flex gap-2">
                  <input
                    type="number"
                    required
                    min="1"
                    value={newItemPrice}
                    onChange={(e) => setNewItemPrice(e.target.value)}
                    placeholder="Price ₹"
                    className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white w-full focus:outline-none focus:ring-1 focus:ring-sky-500"
                  />
                  <button
                    type="submit"
                    disabled={creatingOrder}
                    className="text-xs font-semibold px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition whitespace-nowrap"
                  >
                    {creatingOrder ? '...' : 'Save'}
                  </button>
                </div>
              </div>
            </form>
          )}

          <div className="p-5 flex-1 divide-y divide-gray-100">
            {filteredOrders.length === 0 ? (
              <div className="text-center py-8 text-gray-500 text-sm">
                <Package className="w-10 h-10 mx-auto text-gray-300 mb-2" />
                No matching orders found.
              </div>
            ) : (
              filteredOrders.map((order) => {
                const linkedRefund = refunds.find((r) => r.order_id === order.id)
                return (
                  <div key={order.id} className="py-4 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/70 -mx-2 px-2 rounded-xl transition">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-gray-900 text-sm">Order #{order.id}</span>
                        <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium capitalize">
                          {order.status}
                        </span>
                        {linkedRefund && (
                          <StatusBadge status={linkedRefund.status} type="refund" />
                        )}
                      </div>
                      <div className="text-xs text-gray-500 flex items-center gap-2">
                        <Calendar className="w-3.5 h-3.5 text-gray-400" />
                        <span>Delivered: {order.delivery_date ? new Date(order.delivery_date).toLocaleDateString() : 'Pending'}</span>
                      </div>
                      <p className="text-xs text-gray-600">
                        {order.items.map((i) => `${i.qty}x ${i.name}`).join(', ') || 'No item details'}
                      </p>
                    </div>

                    <div className="flex items-center gap-3">
                      <span className="text-sm font-bold text-gray-900">
                        ₹{order.total_amount.toLocaleString('en-IN')}
                      </span>
                      <Link
                        to={`/orders/${order.id}`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:text-sky-700 bg-sky-50 hover:bg-sky-100 px-3 py-1.5 rounded-lg transition"
                      >
                        Details
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </div>
                  </div>
                )
              })
            )}
          </div>
        </div>

        {/* Support Tickets & Chat Section */}
        <div className="bg-white rounded-2xl border border-gray-200/90 shadow-sm overflow-hidden flex flex-col">
          <div className="p-5 border-b border-gray-100 flex items-center justify-between">
            <h2 className="font-semibold text-gray-900 flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-indigo-600" />
              Support Tickets & AI Chat
            </h2>
            <span className="text-xs bg-gray-100 text-gray-600 px-2.5 py-1 rounded-full font-medium">
              {filteredTickets.length} Tickets
            </span>
          </div>

          <div className="p-5 flex-1 divide-y divide-gray-100">
            {filteredTickets.length === 0 ? (
              <div className="text-center py-8 text-gray-500 text-sm">
                <LifeBuoy className="w-10 h-10 mx-auto text-gray-300 mb-2" />
                <p>No matching support tickets.</p>
                <Link
                  to="/tickets/new"
                  className="mt-2 inline-block text-xs font-medium text-sky-600 hover:underline"
                >
                  Create your first ticket
                </Link>
              </div>
            ) : (
              filteredTickets.map((ticket) => (
                <div key={ticket.id} className="py-4 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/70 -mx-2 px-2 rounded-xl transition">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-semibold text-gray-900 text-sm">#{ticket.id} {ticket.subject}</span>
                      <StatusBadge status={ticket.status} />
                      <StatusBadge status={ticket.priority} type="priority" />
                    </div>
                    <p className="text-xs text-gray-500 line-clamp-1">
                      {ticket.description}
                    </p>
                    <div className="text-[11px] text-gray-400">
                      Category: {ticket.category} {ticket.order_id && `• Order #${ticket.order_id}`} • Created: {new Date(ticket.created_at).toLocaleDateString()}
                    </div>
                  </div>

                  <Link
                    to={`/tickets/${ticket.id}`}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-white bg-sky-600 hover:bg-sky-700 px-3 py-1.5 rounded-lg transition self-start sm:self-auto shadow-xs"
                  >
                    Open Chat
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
