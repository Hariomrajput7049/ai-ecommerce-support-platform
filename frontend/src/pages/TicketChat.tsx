import React, { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Ticket, Message, User, Order } from '../types'
import { useAuth } from '../context/AuthContext'
import { StatusBadge } from '../components/StatusBadge'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import {
  Send,
  Bot,
  User as UserIcon,
  ShieldAlert,
  ArrowLeft,
  LifeBuoy,
  Clock,
  Sparkles,
  Paperclip,
  Package,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  ShoppingBag,
  Copy,
  Check
} from 'lucide-react'

export const TicketChat: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [userOrders, setUserOrders] = useState<Order[]>([])
  const [inputContent, setInputContent] = useState('')
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [linkingOrder, setLinkingOrder] = useState(false)
  const [showOrderPicker, setShowOrderPicker] = useState(false)
  const [manualOrderId, setManualOrderId] = useState('')
  const [showAddOrderForm, setShowAddOrderForm] = useState(false)
  const [newOrderItemName, setNewOrderItemName] = useState('')
  const [newOrderCategory, setNewOrderCategory] = useState('Books')
  const [newOrderPrice, setNewOrderPrice] = useState('450')
  const [creatingOrder, setCreatingOrder] = useState(false)
  const [showPolicyDrawer, setShowPolicyDrawer] = useState(false)
  const [copiedMsgId, setCopiedMsgId] = useState<number | null>(null)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)

  // Staff status update state
  const [updatingStatus, setUpdatingStatus] = useState(false)
  const [statusVal, setStatusVal] = useState('')
  const [priorityVal, setPriorityVal] = useState('')

  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const fetchTicketData = async () => {
    if (!id) return
    setError(null)
    try {
      const ticketData = await request<Ticket>(`/tickets/${id}`)
      setTicket(ticketData)
      setStatusVal(ticketData.status)
      setPriorityVal(ticketData.priority)

      const messagesData = await request<Message[]>(`/tickets/${id}/messages`)
      setMessages(messagesData)

      // Fetch user's orders if customer
      if (user?.role === 'customer') {
        try {
          const orders = await request<Order[]>('/orders')
          setUserOrders(orders)
        } catch {
          // non-blocking
        }
      }
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to load ticket conversation.' })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTicketData()
  }, [id])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const sendMessageText = async (text: string) => {
    if (!text.trim() || sending || !id) return

    setInputContent('')
    setSending(true)
    setError(null)

    try {
      const updatedMessages = await request<Message[]>(`/tickets/${id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ content: text.trim() }),
      })
      setMessages(updatedMessages)
      // Refresh ticket details (status might have changed)
      const refreshedTicket = await request<Ticket>(`/tickets/${id}`)
      setTicket(refreshedTicket)
      setStatusVal(refreshedTicket.status)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to send message. Please retry.' })
      }
    } finally {
      setSending(false)
    }
  }

  const handleLinkOrder = async (orderIdToLink: number) => {
    if (!id || linkingOrder) return
    setLinkingOrder(true)
    setError(null)

    try {
      const updatedTicket = await request<Ticket>(`/tickets/${id}/link-order`, {
        method: 'PATCH',
        body: JSON.stringify({ order_id: orderIdToLink }),
      })
      setTicket(updatedTicket)
      setShowOrderPicker(false)
      // Fetch updated messages (contains customer link note + AI response)
      const updatedMessages = await request<Message[]>(`/tickets/${id}/messages`)
      setMessages(updatedMessages)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: `Failed to link Order #${orderIdToLink}.` })
      }
    } finally {
      setLinkingOrder(false)
    }
  }

  const handleCreateAndLinkOrder = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newOrderItemName.trim() || creatingOrder) return
    const priceNum = parseFloat(newOrderPrice)
    if (isNaN(priceNum) || priceNum <= 0) {
      setError({ message: 'Please enter a valid positive price.' })
      return
    }

    setCreatingOrder(true)
    setError(null)
    try {
      const createdOrder = await request<Order>('/orders', {
        method: 'POST',
        body: JSON.stringify({
          items: [
            {
              name: newOrderItemName.trim(),
              category: newOrderCategory,
              price: priceNum,
              qty: 1,
            },
          ],
          days_ago_delivered: 2,
          status: 'delivered',
        }),
      })
      setUserOrders((prev) => [createdOrder, ...prev])
      setNewOrderItemName('')
      setShowAddOrderForm(false)
      await handleLinkOrder(createdOrder.id)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to create order details.' })
      }
    } finally {
      setCreatingOrder(false)
    }
  }

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    await sendMessageText(inputContent)
  }

  const handleUpdateStatusPriority = async () => {
    if (!id) return
    setUpdatingStatus(true)
    try {
      const updated = await request<Ticket>(`/tickets/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          status: statusVal,
          priority: priorityVal,
        }),
      })
      setTicket(updated)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      }
    } finally {
      setUpdatingStatus(false)
    }
  }

  const isStaff = user?.role === 'agent' || user?.role === 'admin'

  // Generate dynamic, context-aware query suggestions based on conversation & linked order
  const getDynamicSuggestions = (): string[] => {
    if (!ticket) return []
    const cat = ticket.category || 'General'
    const lastAgentMsg = [...messages].reverse().find(m => m.sender_type === 'agent')?.content.toLowerCase() || ''
    const allText = messages.map(m => m.content).join(' ').toLowerCase()

    // 1. If an order IS linked:
    if (ticket.order_id) {
      const orderTotal = ticket.order?.total_amount
      const firstItem = ticket.order?.items?.[0]?.name

      // If a refund was processed:
      if (allText.includes('successfully processed') || ticket.status === 'resolved') {
        return [
          'When will the refund reach my original payment method?',
          'Do I need to return or ship the item back?',
          'Thank you, that resolves my issue!'
        ]
      }

      // If ticket is escalated:
      if (ticket.status === 'escalated' || allText.includes('escalat')) {
        return [
          'How long does staff review usually take?',
          'Can I upload photos of the defect?',
          'Please check the status of my escalation.'
        ]
      }

      // If defect/torn pages or refund is being discussed:
      return [
        orderTotal
          ? `Please process refund of ₹${orderTotal.toLocaleString('en-IN')} for Order #${ticket.order_id}`
          : `Please process refund for Order #${ticket.order_id}`,
        firstItem ? `Can I get a replacement for ${firstItem}?` : 'Can I get a replacement copy instead?',
        `What is the return window for ${cat}?`,
        'Please escalate this ticket to a human manager.'
      ]
    }

    // 2. If NO order is linked yet:
    // Suggest linking existing user orders or asking for clarification
    const orderSuggestions = userOrders.slice(0, 2).map(o => `My Order ID is #${o.id}`)

    if (allText.includes('torn') || allText.includes('page') || allText.includes('broken') || allText.includes('damaged') || allText.includes('defect')) {
      return [
        ...orderSuggestions,
        'Where can I find my Order ID?',
        `What is your return policy for ${cat}?`,
        'Can I get a replacement copy for torn pages?'
      ]
    }

    // 3. Default category-aware query suggestions:
    return [
      ...orderSuggestions,
      `What is the return policy for ${cat}?`,
      'How do I check my order status?',
      'Please escalate my ticket to a human support agent.'
    ]
  }

  const dynamicSuggestions = getDynamicSuggestions()

  const renderSafeMessageContent = (content: string) => {
    return content.split('\n').map((line, lineIdx) => {
      // Process **bold** spans safely without dangerouslySetInnerHTML
      const parts = line.split(/(\*\*.*?\*\*)/g)
      return (
        <React.Fragment key={lineIdx}>
          {lineIdx > 0 && <br />}
          {parts.map((part, partIdx) => {
            if (part.startsWith('**') && part.endsWith('**')) {
              return (
                <strong key={partIdx} className="font-semibold text-gray-900">
                  {part.slice(2, -2)}
                </strong>
              )
            }
            return <React.Fragment key={partIdx}>{part}</React.Fragment>
          })}
        </React.Fragment>
      )
    })
  }

  if (loading) {
    return <LoadingSpinner message="Loading conversation history..." />
  }

  if (error && !ticket) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-8">
        <ErrorMessage message={error.message} code={error.code} onRetry={fetchTicketData} />
        <button
          onClick={() => navigate(-1)}
          className="mt-4 text-sm text-sky-600 hover:underline inline-flex items-center gap-1"
        >
          <ArrowLeft className="w-4 h-4" /> Go Back
        </button>
      </div>
    )
  }

  if (!ticket) return null

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-6 h-[calc(100vh-5rem)] flex flex-col space-y-4">
      {/* Header Bar */}
      <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate(isStaff ? '/staff' : '/')}
            className="p-1.5 rounded-lg text-gray-500 hover:text-gray-800 hover:bg-gray-100 transition"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-base sm:text-lg font-bold text-gray-900">
                Ticket #{ticket.id}: {ticket.subject}
              </h1>
              <StatusBadge status={ticket.status} />
              <StatusBadge status={ticket.priority} type="priority" />
            </div>
            <p className="text-xs text-gray-500 mt-0.5">
              Category: <span className="font-medium text-gray-700">{ticket.category}</span>
              {ticket.order_id && ` • Order #${ticket.order_id}`} • Created {new Date(ticket.created_at).toLocaleDateString()}
            </p>
          </div>
        </div>

        {/* Header Actions: Policy Quick-View + Staff Controls */}
        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={() => setShowPolicyDrawer(!showPolicyDrawer)}
            className={`text-xs font-semibold px-3 py-1.5 rounded-xl border transition inline-flex items-center gap-1.5 ${
              showPolicyDrawer
                ? 'bg-indigo-600 text-white border-indigo-600 shadow-xs'
                : 'bg-indigo-50 text-indigo-700 border-indigo-200 hover:bg-indigo-100'
            }`}
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            {showPolicyDrawer ? 'Hide Policy' : 'Return Policy'}
          </button>

          {isStaff && (
            <div className="flex items-center gap-2 flex-wrap">
              <select
                value={statusVal}
                onChange={(e) => setStatusVal(e.target.value)}
                className="text-xs px-2.5 py-1.5 border border-gray-300 rounded-lg bg-gray-50 font-medium"
              >
                <option value="open">Open</option>
                <option value="in_progress">In Progress</option>
                <option value="awaiting_customer">Awaiting Customer</option>
                <option value="escalated">Escalated</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>

              <select
                value={priorityVal}
                onChange={(e) => setPriorityVal(e.target.value)}
                className="text-xs px-2.5 py-1.5 border border-gray-300 rounded-lg bg-gray-50 font-medium"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>

              <button
                onClick={handleUpdateStatusPriority}
                disabled={updatingStatus}
                className="text-xs font-semibold px-3 py-1.5 bg-gray-800 text-white rounded-lg hover:bg-black transition disabled:opacity-50"
              >
                {updatingStatus ? 'Saving...' : 'Update'}
              </button>
            </div>
          )}
        </div>
      </div>

      {showPolicyDrawer && (
        <div className="bg-indigo-50/70 border border-indigo-200 rounded-2xl p-4 text-xs text-gray-700 space-y-2 animate-message-in">
          <div className="font-bold text-indigo-950 flex items-center justify-between">
            <span>Store Return & Exchange Policy</span>
            <span className="text-[11px] font-medium text-indigo-600">Quick Reference</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <div className="bg-white p-2.5 rounded-xl border border-indigo-100">
              <span className="font-semibold text-gray-900">1. Return Window:</span> Books 15d • Clothing 14d • Kitchen 10d • Electronics 7d
            </div>
            <div className="bg-white p-2.5 rounded-xl border border-indigo-100">
              <span className="font-semibold text-gray-900">2. Return Shipping:</span> Store pays for damaged/wrong/late items; buyer pays change-of-mind.
            </div>
            <div className="bg-white p-2.5 rounded-xl border border-indigo-100">
              <span className="font-semibold text-gray-900">3. Refund & COD:</span> 5–7 working days to original method (UPI/Bank Transfer for COD).
            </div>
          </div>
        </div>
      )}

      {error && <ErrorMessage message={error.message} code={error.code} />}

      {/* Linked Order Banner or Link Order Selector */}
      {ticket.order_id && ticket.order ? (
        <div className="bg-gradient-to-r from-sky-50 to-indigo-50 border border-sky-200/90 rounded-2xl p-3.5 sm:p-4 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start sm:items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-sky-600 text-white flex items-center justify-center flex-shrink-0 shadow-xs">
                <Package className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-bold text-gray-900">
                    Linked Order #{ticket.order.id}
                  </span>
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-800 capitalize">
                    <CheckCircle2 className="w-3 h-3 mr-1" />
                    {ticket.order.status}
                  </span>
                  <span className="text-xs font-semibold text-gray-700 bg-white px-2 py-0.5 rounded-md border border-gray-200">
                    ₹{ticket.order.total_amount.toLocaleString('en-IN')}
                  </span>
                </div>
                <div className="flex items-center gap-2 mt-1 flex-wrap text-xs text-gray-600">
                  {ticket.order.delivery_date && (
                    <span className="inline-flex items-center gap-1 text-gray-500">
                      <Clock className="w-3.5 h-3.5 text-gray-400" />
                      Delivered {new Date(ticket.order.delivery_date).toLocaleDateString()}
                    </span>
                  )}
                  <span>•</span>
                  <span>
                    Items: {ticket.order.items.map(i => `${i.name} (x${i.qty})`).join(', ')}
                  </span>
                </div>
              </div>
            </div>

            {!isStaff && (
              <button
                type="button"
                onClick={() => setShowOrderPicker(!showOrderPicker)}
                className="text-xs text-sky-700 hover:text-sky-900 font-medium inline-flex items-center gap-1 self-start sm:self-center bg-white px-2.5 py-1.5 rounded-lg border border-sky-200 hover:border-sky-300 transition shadow-2xs"
              >
                <RefreshCw className="w-3 h-3" />
                {showOrderPicker ? 'Hide Selector' : 'Change Order'}
              </button>
            )}
          </div>
        </div>
      ) : (
        /* Order NOT linked yet */
        <div className="bg-amber-50/80 border border-amber-200 rounded-2xl p-3.5 sm:p-4 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-500 text-white flex items-center justify-center flex-shrink-0 shadow-xs">
                <ShoppingBag className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-gray-900">
                  No order linked to this ticket yet
                </h3>
                <p className="text-xs text-gray-600 mt-0.5">
                  Link your order so our AI support agent can immediately verify items, return policy windows, and initiate resolution.
                </p>
              </div>
            </div>

            {!isStaff && (
              <button
                type="button"
                onClick={() => setShowOrderPicker(!showOrderPicker)}
                className="text-xs font-semibold px-3 py-1.5 bg-amber-600 hover:bg-amber-700 text-white rounded-xl transition shadow-xs inline-flex items-center gap-1.5 self-start sm:self-center flex-shrink-0"
              >
                <Package className="w-3.5 h-3.5" />
                {showOrderPicker ? 'Close Picker' : 'Link Your Order'}
                {showOrderPicker ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Expandable Order Selector Drawer */}
      {showOrderPicker && !isStaff && (
        <div className="bg-white border border-sky-200 rounded-2xl p-4 shadow-sm animate-in fade-in duration-200 space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-bold text-gray-800 uppercase tracking-wider flex items-center gap-1.5">
              <Package className="w-4 h-4 text-sky-600" />
              Select an Order to Link
            </h4>
            <span className="text-[11px] text-gray-400">
              Linking an order immediately prompts the AI to evaluate returns & refunds
            </span>
          </div>

          {userOrders.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
              {userOrders.map((ord) => {
                const itemNames = ord.items.map(i => i.name).join(', ')
                const isCurrent = ticket.order_id === ord.id

                return (
                  <button
                    key={ord.id}
                    type="button"
                    disabled={linkingOrder || isCurrent}
                    onClick={() => handleLinkOrder(ord.id)}
                    className={`p-3 rounded-xl border text-left transition flex flex-col justify-between ${
                      isCurrent
                        ? 'border-sky-500 bg-sky-50/50 cursor-default ring-1 ring-sky-500'
                        : 'border-gray-200 hover:border-sky-300 hover:bg-sky-50/30'
                    }`}
                  >
                    <div className="flex items-center justify-between w-full mb-1">
                      <span className="text-xs font-bold text-gray-900">
                        Order #{ord.id}
                      </span>
                      <span className="text-xs font-semibold text-sky-700">
                        ₹{ord.total_amount.toLocaleString('en-IN')}
                      </span>
                    </div>
                    <p className="text-[11px] text-gray-600 line-clamp-1 mb-2">
                      {itemNames || 'Order item'}
                    </p>
                    <div className="flex items-center justify-between text-[10px] text-gray-400 pt-1.5 border-t border-gray-100">
                      <span className="capitalize">{ord.status}</span>
                      {isCurrent ? (
                        <span className="text-sky-600 font-semibold">Currently Linked</span>
                      ) : (
                        <span className="text-sky-600 font-medium hover:underline">Click to Link →</span>
                      )}
                    </div>
                  </button>
                )
              })}
            </div>
          ) : (
            <div className="text-xs text-gray-500 py-2">
              No orders found in your account history.
            </div>
          )}

          {/* Manual Order ID Entry & Add Order Form Toggle */}
          <div className="pt-2 border-t border-gray-100 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-500 whitespace-nowrap">Or enter Order ID manually:</span>
              <input
                type="number"
                value={manualOrderId}
                onChange={(e) => setManualOrderId(e.target.value)}
                placeholder="e.g. 1"
                className="text-xs px-2.5 py-1.5 border border-gray-300 rounded-lg w-24 focus:outline-none focus:ring-1 focus:ring-sky-500"
              />
              <button
                type="button"
                disabled={!manualOrderId.trim() || linkingOrder}
                onClick={() => {
                  const oid = parseInt(manualOrderId, 10)
                  if (oid) handleLinkOrder(oid)
                }}
                className="text-xs font-semibold px-3 py-1.5 bg-sky-600 text-white rounded-lg hover:bg-sky-700 transition disabled:opacity-40"
              >
                {linkingOrder ? 'Linking...' : 'Link Order ID'}
              </button>
            </div>

            <button
              type="button"
              onClick={() => setShowAddOrderForm(!showAddOrderForm)}
              className="text-xs font-semibold text-sky-700 hover:text-sky-900 bg-sky-50 hover:bg-sky-100 px-3 py-1.5 rounded-lg border border-sky-200 transition"
            >
              {showAddOrderForm ? 'Cancel New Order' : '+ Add Your Order Details'}
            </button>
          </div>

          {showAddOrderForm && (
            <form onSubmit={handleCreateAndLinkOrder} className="mt-3 p-3 bg-gray-50 rounded-xl border border-gray-200 space-y-3">
              <div className="text-xs font-bold text-gray-700">
                Add Order Details (will automatically link to this ticket & trigger AI analysis)
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                <input
                  type="text"
                  required
                  value={newOrderItemName}
                  onChange={(e) => setNewOrderItemName(e.target.value)}
                  placeholder="Item Name (e.g. Sample Question Paper Book)"
                  className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
                <select
                  value={newOrderCategory}
                  onChange={(e) => setNewOrderCategory(e.target.value)}
                  className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-sky-500"
                >
                  <option value="Books">Books (15-day window)</option>
                  <option value="Electronics">Electronics (7-day window)</option>
                  <option value="Clothing">Clothing (14-day window)</option>
                  <option value="Home & Kitchen">Home & Kitchen (10-day window)</option>
                  <option value="General">General</option>
                </select>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    required
                    min="1"
                    step="any"
                    value={newOrderPrice}
                    onChange={(e) => setNewOrderPrice(e.target.value)}
                    placeholder="Price (₹)"
                    className="text-xs px-3 py-2 border border-gray-300 rounded-lg bg-white w-full focus:outline-none focus:ring-1 focus:ring-sky-500"
                  />
                  <button
                    type="submit"
                    disabled={creatingOrder || !newOrderItemName.trim()}
                    className="text-xs font-semibold px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition whitespace-nowrap disabled:opacity-40"
                  >
                    {creatingOrder ? 'Saving...' : 'Save & Link'}
                  </button>
                </div>
              </div>
            </form>
          )}
        </div>
      )}

      {/* Chat Messages Container */}
      <div className="flex-1 bg-white rounded-2xl border border-gray-200 shadow-sm p-4 sm:p-6 overflow-y-auto space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-12 text-gray-400 text-sm">
            <LifeBuoy className="w-12 h-12 mx-auto text-gray-300 mb-2" />
            No messages yet. Send a message to chat with the support assistant.
          </div>
        ) : (
          messages.map((msg) => {
            const isMe =
              (!isStaff && msg.sender_type === 'customer') ||
              (isStaff && msg.sender_type === 'staff')
            const isAgent = msg.sender_type === 'agent'
            const isStaffMsg = msg.sender_type === 'staff'

            return (
              <div
                key={msg.id}
                className={`flex gap-3 max-w-[85%] animate-message-in ${isMe ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}
              >
                {/* Avatar Icon */}
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-bold ${
                    isAgent
                      ? 'bg-sky-600 text-white'
                      : isStaffMsg
                      ? 'bg-purple-600 text-white'
                      : 'bg-gray-200 text-gray-700'
                  }`}
                >
                  {isAgent ? <Bot className="w-4 h-4" /> : isStaffMsg ? 'S' : <UserIcon className="w-4 h-4" />}
                </div>

                {/* Message Bubble */}
                <div className="space-y-1">
                  <div className={`flex items-center gap-2 text-[11px] text-gray-400 ${isMe ? 'justify-end' : ''}`}>
                    <span className="font-semibold text-gray-700 capitalize">
                      {isAgent ? 'AI Support Assistant' : isStaffMsg ? 'Support Specialist' : 'Customer'}
                    </span>
                    <span>{new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                  </div>

                  <div
                    className={`p-3.5 rounded-2xl text-sm leading-relaxed relative group ${
                      isMe
                        ? 'bg-sky-600 text-white rounded-tr-none'
                        : isStaffMsg
                        ? 'bg-purple-50 border border-purple-200 text-purple-950 rounded-tl-none'
                        : 'bg-gray-100 text-gray-800 rounded-tl-none border border-gray-200/50'
                    }`}
                  >
                    {/* Safe React text & markdown bolding, NO dangerouslySetInnerHTML */}
                    <div className="whitespace-pre-wrap break-words">{renderSafeMessageContent(msg.content)}</div>
                    {isAgent && (
                      <button
                        type="button"
                        onClick={() => {
                          navigator.clipboard?.writeText(msg.content)
                          setCopiedMsgId(msg.id)
                          setTimeout(() => setCopiedMsgId(null), 1500)
                        }}
                        className="mt-2 inline-flex items-center gap-1 text-[10px] font-medium text-gray-400 hover:text-sky-600 transition"
                        title="Copy AI response"
                      >
                        {copiedMsgId === msg.id ? (
                          <>
                            <Check className="w-3 h-3 text-emerald-500" />
                            <span className="text-emerald-600">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3 h-3" />
                            <span>Copy reply</span>
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            )
          })
        )}

        {sending && (
          <div className="flex gap-3 max-w-[85%] mr-auto items-center text-xs text-gray-400">
            <div className="w-8 h-8 rounded-full bg-sky-100 text-sky-600 flex items-center justify-center">
              <Bot className="w-4 h-4 animate-pulse" />
            </div>
            <div className="p-3 bg-gray-50 border border-gray-200 rounded-2xl rounded-tl-none flex items-center gap-2">
              <LoadingSpinner size="sm" message="" />
              <span className="text-gray-500">AI Support Agent is typing & verifying policies...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Customer Dynamic Context-Aware Queries */}
      {!isStaff && dynamicSuggestions.length > 0 && (
        <div className="space-y-1.5">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-gray-500 uppercase tracking-wider px-1">
            <Sparkles className="w-3.5 h-3.5 text-sky-500" />
            <span>Suggested follow-up queries (click to ask):</span>
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1 text-xs no-scrollbar">
            {dynamicSuggestions.map((prompt, idx) => (
              <button
                key={idx}
                type="button"
                disabled={sending}
                onClick={() => sendMessageText(prompt)}
                className="flex-shrink-0 bg-white hover:bg-sky-50 border border-gray-200 hover:border-sky-300 text-gray-700 hover:text-sky-700 px-3 py-1.5 rounded-full transition shadow-xs flex items-center gap-1.5 group disabled:opacity-50"
                title="Click to ask this query directly"
              >
                <span>{prompt}</span>
                <Send className="w-3 h-3 text-gray-400 group-hover:text-sky-600 transition" />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input Form */}
      <form onSubmit={handleSendMessage} className="bg-white p-2 sm:p-3 rounded-2xl border border-gray-200 shadow-sm flex items-center gap-2">
        <input
          type="text"
          value={inputContent}
          onChange={(e) => setInputContent(e.target.value)}
          placeholder={
            isStaff
              ? 'Reply as support staff (will be visible to customer)...'
              : 'Ask a question or request a refund from the AI assistant...'
          }
          className="flex-1 px-4 py-2.5 text-sm rounded-xl focus:outline-none focus:ring-1 focus:ring-sky-500 bg-transparent text-gray-900"
          disabled={sending}
        />
        <button
          type="submit"
          disabled={!inputContent.trim() || sending}
          className="p-2.5 sm:px-5 sm:py-2.5 bg-sky-600 hover:bg-sky-700 text-white rounded-xl text-sm font-semibold transition disabled:opacity-40 flex items-center gap-1.5 shadow-sm"
        >
          <Send className="w-4 h-4" />
          <span className="hidden sm:inline">Send</span>
        </button>
      </form>
    </div>
  )
}
