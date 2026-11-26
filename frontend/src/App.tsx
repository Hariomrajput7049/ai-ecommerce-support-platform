import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { Navbar } from './components/Navbar'
import { LoadingSpinner } from './components/LoadingSpinner'

import { Login } from './pages/Login'
import { Register } from './pages/Register'
import { CustomerDashboard } from './pages/CustomerDashboard'
import { OrderDetail } from './pages/OrderDetail'
import { CreateTicket } from './pages/CreateTicket'
import { TicketChat } from './pages/TicketChat'
import { StaffDashboard } from './pages/StaffDashboard'
import { EscalationReview } from './pages/EscalationReview'

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth()
  if (loading) return <LoadingSpinner message="Checking authentication..." />
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

const StaffRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth()
  if (loading) return <LoadingSpinner message="Checking staff credentials..." />
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== 'agent' && user.role !== 'admin') {
    return <Navigate to="/" replace />
  }
  return <>{children}</>
}

export function AppContent() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col text-slate-900 font-sans">
      <Navbar />
      <main className="flex-1">
        <Routes>
          {/* Public Routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Customer Protected Routes */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <CustomerDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/orders/:id"
            element={
              <ProtectedRoute>
                <OrderDetail />
              </ProtectedRoute>
            }
          />
          <Route
            path="/tickets/new"
            element={
              <ProtectedRoute>
                <CreateTicket />
              </ProtectedRoute>
            }
          />
          <Route
            path="/tickets/:id"
            element={
              <ProtectedRoute>
                <TicketChat />
              </ProtectedRoute>
            }
          />

          {/* Staff Protected Routes */}
          <Route
            path="/staff"
            element={
              <StaffRoute>
                <StaffDashboard />
              </StaffRoute>
            }
          />
          <Route
            path="/staff/escalations"
            element={
              <StaffRoute>
                <EscalationReview />
              </StaffRoute>
            }
          />

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </BrowserRouter>
  )
}
