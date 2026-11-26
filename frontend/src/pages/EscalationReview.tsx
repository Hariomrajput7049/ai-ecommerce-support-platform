import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { request, ApiException } from '../api/client'
import { Escalation, User, EscalationDecision } from '../types'
import { StatusBadge } from '../components/StatusBadge'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { ErrorMessage } from '../components/ErrorMessage'
import {
  ShieldAlert,
  CheckCircle,
  XCircle,
  HelpCircle,
  UserCheck,
  ArrowLeft,
  FileText,
  AlertTriangle,
  Send
} from 'lucide-react'

export const EscalationReview: React.FC = () => {
  const [escalations, setEscalations] = useState<Escalation[]>([])
  const [staffUsers, setStaffUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [decisionFilter, setDecisionFilter] = useState<string>('all')
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)
  const [successMsg, setSuccessMsg] = useState('')

  // Modal / Action state
  const [selectedEscalation, setSelectedEscalation] = useState<Escalation | null>(null)
  const [actionType, setActionType] = useState<EscalationDecision | 'note' | null>(null)
  const [actionNote, setActionNote] = useState('')
  const [submittingAction, setSubmittingAction] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    setError(null)
    try {
      const [escData, staffData] = await Promise.all([
        request<Escalation[]>('/escalations'),
        request<User[]>('/users/staff'),
      ])
      setEscalations(escData)
      setStaffUsers(staffData)
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to load escalations.' })
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  const handleAssign = async (escalationId: number, assignedToId: number) => {
    try {
      const updated = await request<Escalation>(`/escalations/${escalationId}/assign`, {
        method: 'POST',
        body: JSON.stringify({ assigned_to: assignedToId }),
      })
      setEscalations(escalations.map((e) => (e.id === updated.id ? updated : e)))
      setSuccessMsg(`Escalation #${escalationId} assigned successfully!`)
    } catch (err: any) {
      setError({ message: err.message || 'Failed to assign escalation.' })
    }
  }

  const handleExecuteDecision = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedEscalation || !actionType) return

    setSubmittingAction(true)
    setError(null)
    setSuccessMsg('')

    try {
      if (actionType === 'note') {
        const updated = await request<Escalation>(`/escalations/${selectedEscalation.id}/notes`, {
          method: 'POST',
          body: JSON.stringify({ internal_note: actionNote }),
        })
        setEscalations(escalations.map((esc) => (esc.id === updated.id ? updated : esc)))
        setSuccessMsg(`Internal note added to Escalation #${selectedEscalation.id}.`)
      } else {
        const updated = await request<Escalation>(`/escalations/${selectedEscalation.id}/decide`, {
          method: 'POST',
          body: JSON.stringify({
            decision: actionType,
            note: actionNote,
          }),
        })
        setEscalations(escalations.map((esc) => (esc.id === updated.id ? updated : esc)))
        setSuccessMsg(`Decision '${actionType.toUpperCase()}' applied to Escalation #${selectedEscalation.id}! Customer notified.`)
      }

      setSelectedEscalation(null)
      setActionType(null)
      setActionNote('')
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Failed to record decision.' })
      }
    } finally {
      setSubmittingAction(false)
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-6 border-b border-gray-200 gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Link to="/staff" className="text-gray-500 hover:text-gray-800 transition">
              <ArrowLeft className="w-5 h-5" />
            </Link>
            <h1 className="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
              <ShieldAlert className="w-7 h-7 text-rose-600" />
              High-Value Escalation Review Queue
            </h1>
          </div>
          <p className="text-sm text-gray-500 mt-1 ml-7">
            Review refund requests over ₹5,000, assign team specialists, and execute audited refund decisions.
          </p>
        </div>
      </div>

      {error && <ErrorMessage message={error.message} code={error.code} />}
      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-xl">
          {successMsg}
        </div>
      )}

      {loading ? (
        <LoadingSpinner message="Loading escalation queue..." />
      ) : (
        <>
          {/* Interactive Filter Tabs */}
          <div className="flex flex-wrap items-center gap-2">
            {[
              { key: 'all', label: 'All Escalations', count: escalations.length },
              { key: 'pending', label: 'Pending Review', count: escalations.filter((e) => e.decision === 'pending').length },
              { key: 'approved', label: 'Approved', count: escalations.filter((e) => e.decision === 'approved').length },
              { key: 'rejected', label: 'Rejected', count: escalations.filter((e) => e.decision === 'rejected').length },
              { key: 'more_info_requested', label: 'More Info', count: escalations.filter((e) => e.decision === 'more_info_requested').length },
            ].map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setDecisionFilter(tab.key)}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition flex items-center gap-1.5 ${
                  decisionFilter === tab.key
                    ? 'bg-sky-600 text-white border-sky-600 shadow-xs'
                    : 'bg-white text-gray-600 border-gray-200 hover:border-sky-300 hover:text-sky-700'
                }`}
              >
                <span>{tab.label}</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
                  decisionFilter === tab.key ? 'bg-white/20 text-white' : 'bg-gray-100 text-gray-700'
                }`}>
                  {tab.count}
                </span>
              </button>
            ))}
          </div>

          {escalations.filter((e) => decisionFilter === 'all' || e.decision === decisionFilter).length === 0 ? (
            <div className="bg-white rounded-2xl border border-gray-200 p-12 text-center text-gray-500 text-sm">
              <ShieldAlert className="w-12 h-12 mx-auto text-gray-300 mb-2" />
              No escalations match this filter.
            </div>
          ) : (
            <div className="space-y-4">
              {escalations
                .filter((e) => decisionFilter === 'all' || e.decision === decisionFilter)
                .map((esc) => {
            const isPending = esc.decision === 'pending'
            return (
              <div
                key={esc.id}
                className="bg-white rounded-2xl border border-gray-200 shadow-sm p-6 space-y-4 hover:border-gray-300 transition"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-gray-100">
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-900 text-base">Escalation #{esc.id}</span>
                    <StatusBadge status={esc.priority} type="priority" />
                    <StatusBadge status={esc.decision} type="decision" />
                  </div>
                  <div className="text-xs text-gray-400">
                    Created: {new Date(esc.created_at).toLocaleString()}
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  {/* Left Column: Summary and Ticket Link */}
                  <div className="lg:col-span-2 space-y-3">
                    <div>
                      <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
                        Summary
                      </p>
                      <p className="text-sm font-medium text-gray-900 mt-0.5">{esc.summary}</p>
                    </div>

                    {esc.internal_note && (
                      <div className="p-3 bg-amber-50/70 border border-amber-200 rounded-xl text-xs text-amber-950">
                        <p className="font-semibold text-amber-900 mb-1 flex items-center gap-1">
                          <FileText className="w-3.5 h-3.5" /> Internal Notes & Audit Trail:
                        </p>
                        <p className="whitespace-pre-wrap">{esc.internal_note}</p>
                      </div>
                    )}

                    <div className="flex items-center gap-2 pt-1">
                      <Link
                        to={`/tickets/${esc.ticket_id}`}
                        className="text-xs font-semibold text-sky-600 hover:underline inline-flex items-center gap-1"
                      >
                        View Ticket #{esc.ticket_id} & Customer Chat History →
                      </Link>
                    </div>
                  </div>

                  {/* Right Column: Assignment & Decision Actions */}
                  <div className="bg-gray-50 p-4 rounded-xl border border-gray-200 flex flex-col justify-between space-y-4">
                    <div>
                      <label className="block text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1.5 flex items-center gap-1">
                        <UserCheck className="w-3.5 h-3.5" /> Assigned Staff
                      </label>
                      <select
                        value={esc.assigned_to || ''}
                        onChange={(e) => handleAssign(esc.id, parseInt(e.target.value, 10))}
                        className="w-full text-xs px-2.5 py-1.5 border border-gray-300 rounded-lg bg-white font-medium"
                      >
                        <option value="">Unassigned</option>
                        {staffUsers.map((st) => (
                          <option key={st.id} value={st.id}>
                            {st.name} ({st.role})
                          </option>
                        ))}
                      </select>
                    </div>

                    {isPending ? (
                      <div className="space-y-2">
                        <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
                          Resolution Actions
                        </p>
                        <div className="grid grid-cols-3 gap-1.5">
                          <button
                            onClick={() => {
                              setSelectedEscalation(esc)
                              setActionType('approved')
                              setActionNote('High-value refund verified and approved.')
                            }}
                            className="flex items-center justify-center gap-1 py-1.5 px-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold transition"
                            title="Approve refund"
                          >
                            <CheckCircle className="w-3.5 h-3.5" /> Approve
                          </button>
                          <button
                            onClick={() => {
                              setSelectedEscalation(esc)
                              setActionType('rejected')
                              setActionNote('Does not satisfy high-value exception criteria.')
                            }}
                            className="flex items-center justify-center gap-1 py-1.5 px-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg text-xs font-semibold transition"
                            title="Reject refund"
                          >
                            <XCircle className="w-3.5 h-3.5" /> Reject
                          </button>
                          <button
                            onClick={() => {
                              setSelectedEscalation(esc)
                              setActionType('more_info_requested')
                              setActionNote('Please upload photos showing the serial number and defect.')
                            }}
                            className="flex items-center justify-center gap-1 py-1.5 px-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-xs font-semibold transition"
                            title="Request more information"
                          >
                            <HelpCircle className="w-3.5 h-3.5" /> More Info
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-2 text-xs font-semibold text-gray-500 bg-white border border-gray-200 rounded-lg">
                        Decision Finalized ({esc.decision.toUpperCase()})
                      </div>
                    )}

                    <button
                      onClick={() => {
                        setSelectedEscalation(esc)
                        setActionType('note')
                        setActionNote('')
                      }}
                      className="text-xs text-gray-600 hover:text-gray-900 underline text-center"
                    >
                      + Add Internal Note
                    </button>
                  </div>
                </div>
              </div>
            )
          })}
            </div>
          )}
        </>
      )}

      {/* Decision / Note Modal */}
      {selectedEscalation && actionType && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-gray-200">
            <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2 mb-1 capitalize">
              {actionType === 'note' ? 'Add Internal Note' : `Confirm Decision: ${actionType.replace(/_/g, ' ')}`}
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Escalation #{selectedEscalation.id} (Ticket #{selectedEscalation.ticket_id})
            </p>

            <form onSubmit={handleExecuteDecision} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
                  {actionType === 'note' ? 'Internal Note' : 'Decision Rationale / Message to Customer'} *
                </label>
                <textarea
                  required
                  rows={4}
                  value={actionNote}
                  onChange={(e) => setActionNote(e.target.value)}
                  placeholder="Enter notes or explanation for customer..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedEscalation(null)
                    setActionType(null)
                  }}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-xl text-sm font-medium hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingAction}
                  className={`px-4 py-2 text-white rounded-xl text-sm font-semibold transition disabled:opacity-50 ${
                    actionType === 'approved'
                      ? 'bg-emerald-600 hover:bg-emerald-700'
                      : actionType === 'rejected'
                      ? 'bg-rose-600 hover:bg-rose-700'
                      : actionType === 'more_info_requested'
                      ? 'bg-purple-600 hover:bg-purple-700'
                      : 'bg-gray-800 hover:bg-black'
                  }`}
                >
                  {submittingAction ? <LoadingSpinner size="sm" message="" /> : 'Confirm Action'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
