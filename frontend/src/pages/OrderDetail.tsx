import React, { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Order, Refund, Ticket } from '../types'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import { RefundProgressTracker } from '../components/RefundProgressTracker'
import { StatusBadge } from '../components/StatusBadge'
import {
  Package,
  Calendar,
  ArrowLeft,
  RotateCcw,
  ShieldCheck,
  Check,
  LifeBuoy
} from 'lucide-react'

export const OrderDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const [order, setOrder] = useState<Order | null>(null)
  const [refunds, setRefunds] = useState<Refund[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)

  // Refund request modal state
  const [showRefundModal, setShowRefundModal] = useState(false)
  const [refundReason, setRefundReason] = useState('')
  const [submittingRefund, setSubmittingRefund] = useState(false)
  const [refundSuccessMsg, setRefundSuccessMsg] = useState('')

  const fetchOrderDetail = async () => {
    if (!id) return
    setLoading(true)
    setError(null)
    try {
      const [orderData, allRefunds] = await Promise.all([
        request<Order>(`/orders/${id}`),
        request<Refund[]>('/refunds'),
      ])
      setOrder(orderData)
      setRefunds(allRefunds.filter((r) => r.order_id === parseInt(id, 10)))
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to load order details.' })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchOrderDetail()
  }, [id])

  const handleRequestRefund = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!order) return

    setSubmittingRefund(true)
    setError(null)
    setRefundSuccessMsg('')

    try {
      // 1. Create a support ticket linked to this order
      const ticket = await request<Ticket>('/tickets', {
        method: 'POST',
        body: JSON.stringify({
          category: order.items[0]?.category || 'General',
          subject: `Refund request for Order #${order.id}`,
          description: refundReason || 'Customer requested return and refund from order details page.',
          order_id: order.id,
        }),
      })

      // 2. Submit refund request
      await request<Refund>('/refunds', {
        method: 'POST',
        body: JSON.stringify({
          order_id: order.id,
          ticket_id: ticket.id,
          amount: order.total_amount,
          reason: refundReason,
        }),
      })

      setRefundSuccessMsg(`Refund request submitted successfully! Linked Ticket #${ticket.id}.`)
      setShowRefundModal(false)
      fetchOrderDetail()
    } catch (err: any) {
      if (err instanceof ApiException) {
        if (err.status === 202) {
          // Escalation required
          setRefundSuccessMsg(err.message)
          setShowRefundModal(false)
          fetchOrderDetail()
        } else {
          setError({ message: err.message, code: err.code })
        }
      } else {
        setError({ message: 'Could not submit refund request.' })
      }
    } finally {
      setSubmittingRefund(false)
    }
  }

  if (loading) {
    return <LoadingSpinner message="Loading order details..." />
  }

  if (error && !order) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-8">
        <ErrorMessage message={error.message} code={error.code} onRetry={fetchOrderDetail} />
        <button
          onClick={() => navigate('/')}
          className="mt-4 text-sm text-sky-600 hover:underline inline-flex items-center gap-1"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Orders
        </button>
      </div>
    )
  }

  if (!order) return null

  const activeRefund = refunds[0]

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <button
        onClick={() => navigate('/')}
        className="inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-800 transition"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Dashboard
      </button>

      {error && <ErrorMessage message={error.message} code={error.code} />}
      {refundSuccessMsg && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm flex items-center gap-2">
          <Check className="w-5 h-5 text-emerald-600" />
          <span>{refundSuccessMsg}</span>
        </div>
      )}

      {/* Main Order Card */}
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-6 sm:p-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-6 border-b border-gray-100 gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-gray-900">Order #{order.id}</h1>
              <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 text-slate-800 font-semibold capitalize">
                {order.status}
              </span>
            </div>
            <p className="text-xs text-gray-500 mt-1 flex items-center gap-2">
              <Calendar className="w-3.5 h-3.5 text-gray-400" />
              Delivered: {order.delivery_date ? new Date(order.delivery_date).toLocaleDateString() : 'N/A'} • Placed: {new Date(order.created_at).toLocaleDateString()}
            </p>
          </div>

          {!activeRefund && (
            <button
              onClick={() => setShowRefundModal(true)}
              className="inline-flex items-center gap-2 px-4 py-2 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-xl text-sm font-semibold transition"
            >
              <RotateCcw className="w-4 h-4" />
              Request Refund
            </button>
          )}
        </div>

        {/* Interactive Return Window Gauge */}
        {(() => {
          const cat = (order.items[0]?.category || 'General').toLowerCase()
          const windowDays = cat.includes('book') ? 15 : cat.includes('cloth') ? 14 : cat.includes('kitchen') ? 10 : cat.includes('perish') ? 0 : 7
          const deliveredMs = order.delivery_date ? new Date(order.delivery_date).getTime() : Date.now()
          const daysElapsed = Math.max(0, Math.floor((Date.now() - deliveredMs) / (1000 * 60 * 60 * 24)))
          const daysLeft = Math.max(0, windowDays - daysElapsed)
          const pct = windowDays > 0 ? Math.min(100, Math.round((daysLeft / windowDays) * 100)) : 0
          const isExpired = daysElapsed > windowDays

          return (
            <div className="my-5 p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-gray-800 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-sky-600" />
                  Return Policy Window ({order.items[0]?.category || 'General'}: {windowDays} days)
                </span>
                <span className={`font-bold ${isExpired ? 'text-rose-600' : 'text-emerald-600'}`}>
                  {isExpired ? `Window Expired (${daysElapsed}d since delivery)` : `${daysLeft} days remaining`}
                </span>
              </div>
              <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${isExpired ? 'bg-rose-500' : 'bg-emerald-500'}`}
                  style={{ width: `${isExpired ? 100 : pct}%` }}
                />
              </div>
              <p className="text-[11px] text-gray-500">
                Defective, damaged, or misdescribed items are always covered for return or replacement.
                {order.total_amount > 5000 && ' Orders above ₹5,000 go through supervisor escalation review.'}
              </p>
            </div>
          )
        })()}

        {/* Refund Progress Tracker */}
        {activeRefund && (
          <div className="my-6">
            <RefundProgressTracker
              status={activeRefund.status}
              amount={activeRefund.amount}
              date={activeRefund.created_at}
            />
          </div>
        )}

        {/* Order Items Table */}
        <div className="mt-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-gray-700 mb-3">
            Purchased Items
          </h2>
          <div className="divide-y divide-gray-100 border border-gray-100 rounded-xl overflow-hidden">
            {order.items.map((item) => (
              <div key={item.id} className="p-4 flex items-center justify-between text-sm">
                <div>
                  <p className="font-semibold text-gray-900">{item.name}</p>
                  <p className="text-xs text-gray-500">
                    Category: <span className="font-medium text-gray-700">{item.category}</span> • Qty: {item.qty}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-bold text-gray-900">₹{(item.price * item.qty).toLocaleString('en-IN')}</p>
                  <p className="text-xs text-gray-400">₹{item.price} each</p>
                </div>
              </div>
            ))}
          </div>

          <div className="flex justify-between items-center pt-4 px-2">
            <span className="text-sm font-semibold text-gray-600">Total Paid:</span>
            <span className="text-lg font-bold text-gray-900">₹{order.total_amount.toLocaleString('en-IN')}</span>
          </div>
        </div>
      </div>

      {/* Refund Modal */}
      {showRefundModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-gray-200 animate-in fade-in zoom-in-95 duration-150">
            <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2 mb-2">
              <RotateCcw className="w-5 h-5 text-rose-600" />
              Request Refund for Order #{order.id}
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              All refund requests are verified server-side against return windows and product category guidelines.
            </p>

            <form onSubmit={handleRequestRefund} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
                  Refund Amount
                </label>
                <input
                  type="text"
                  disabled
                  value={`₹${order.total_amount.toLocaleString('en-IN')}`}
                  className="w-full px-3 py-2 bg-gray-50 border border-gray-200 rounded-lg text-sm text-gray-700 font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
                  Reason for Return *
                </label>
                <textarea
                  required
                  minLength={3}
                  rows={3}
                  value={refundReason}
                  onChange={(e) => setRefundReason(e.target.value)}
                  placeholder="e.g. Defective item, size issue, or damaged package..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-rose-500 text-sm"
                />
              </div>

              <div className="pt-2 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setShowRefundModal(false)}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-xl text-sm font-medium hover:bg-gray-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingRefund}
                  className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-xl text-sm font-semibold transition disabled:opacity-50"
                >
                  {submittingRefund ? <LoadingSpinner size="sm" message="" /> : 'Confirm Request'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
