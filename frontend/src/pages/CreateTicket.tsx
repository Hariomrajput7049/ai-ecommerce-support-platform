import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Order, Ticket } from '../types'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import { LifeBuoy, ArrowLeft, Send } from 'lucide-react'

export const CreateTicket: React.FC = () => {
  const [category, setCategory] = useState('Electronics')
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [orderId, setOrderId] = useState<string>('')
  const [orders, setOrders] = useState<Order[]>([])
  const [loadingOrders, setLoadingOrders] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)

  const navigate = useNavigate()

  useEffect(() => {
    const fetchOrders = async () => {
      try {
        const data = await request<Order[]>('/orders')
        setOrders(data)
      } catch (err) {
        // non-blocking
      } finally {
        setLoadingOrders(false)
      }
    }
    fetchOrders()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (subject.trim().length < 3) {
      setError({ message: 'Subject must be at least 3 characters.' })
      return
    }
    if (description.trim().length < 5) {
      setError({ message: 'Description must be at least 5 characters.' })
      return
    }

    setSubmitting(true)
    try {
      const payload: any = {
        category,
        subject: subject.trim(),
        description: description.trim(),
        order_id: orderId ? parseInt(orderId, 10) : null,
      }

      const res = await request<Ticket>('/tickets', {
        method: 'POST',
        body: JSON.stringify(payload),
      })

      navigate(`/tickets/${res.id}`)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to create support ticket. Please try again.' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
      <button
        onClick={() => navigate(-1)}
        className="inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-800 mb-6 transition"
      >
        <ArrowLeft className="w-4 h-4" />
        Back
      </button>

      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-3 mb-6 pb-4 border-b border-gray-100">
          <div className="w-10 h-10 bg-sky-100 text-sky-600 rounded-xl flex items-center justify-center">
            <LifeBuoy className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Raise New Support Ticket</h1>
            <p className="text-xs text-gray-500">
              Our automated AI agent and support staff will assist you with resolution.
            </p>
          </div>
        </div>

        {error && <ErrorMessage message={error.message} code={error.code} />}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1.5">
                Category *
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
              >
                <option value="Electronics">Electronics (7 Days Window)</option>
                <option value="Clothing">Clothing & Fashion (14 Days Window)</option>
                <option value="Books">Books & Media (15 Days Window)</option>
                <option value="Home & Kitchen">Home & Kitchen (10 Days Window)</option>
                <option value="Perishables">Perishables (0 Days / Non-returnable)</option>
                <option value="General">General Inquiry</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1.5">
                Related Order (Optional)
              </label>
              <select
                value={orderId}
                onChange={(e) => setOrderId(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
              >
                <option value="">None / General Inquiry</option>
                {orders.map((o) => (
                  <option key={o.id} value={o.id}>
                    Order #{o.id} - ₹{o.total_amount} ({o.items[0]?.name || 'Items'})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1.5">
              Subject *
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. Broken screen or refund request"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1.5">
              Description / Details *
            </label>
            <textarea
              required
              minLength={5}
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what happened or why you are requesting a refund..."
              className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
            />
          </div>

          <div className="pt-3 border-t border-gray-100 flex justify-end">
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-sky-600 hover:bg-sky-700 text-white rounded-xl text-sm font-semibold shadow-sm transition disabled:opacity-50"
            >
              {submitting ? (
                <LoadingSpinner size="sm" message="" />
              ) : (
                <>
                  <Send className="w-4 h-4" />
                  Submit & Open AI Chat
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
