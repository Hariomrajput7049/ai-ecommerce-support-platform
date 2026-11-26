import React, { useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  ShoppingBag,
  LifeBuoy,
  LogOut,
  ShieldAlert,
  User as UserIcon,
  Menu,
  X,
  FileText,
  Sparkles
} from 'lucide-react'

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const isStaff = user?.role === 'agent' || user?.role === 'admin'
  const isActive = (path: string) => location.pathname === path

  return (
    <nav className="bg-white/85 backdrop-blur-md border-b border-gray-200/80 sticky top-0 z-50 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          {/* Logo and Brand */}
          <div className="flex items-center">
            <Link to="/" className="flex items-center gap-2.5 group">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 text-white flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
                <ShoppingBag className="w-5 h-5" />
              </div>
              <div className="flex flex-col">
                <span className="font-bold text-lg tracking-tight text-gray-900 leading-none">
                  ShopSupport <span className="text-sky-600">AI</span>
                </span>
                <span className="text-[10px] font-medium text-emerald-600 flex items-center gap-1 mt-0.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  AI Agent Online
                </span>
              </div>
            </Link>

            {/* Desktop Navigation Links */}
            {user && (
              <div className="hidden md:flex ml-8 space-x-2">
                {!isStaff ? (
                  <>
                    <Link
                      to="/"
                      className={`px-3.5 py-2 rounded-xl text-sm font-medium transition ${
                        isActive('/')
                          ? 'bg-sky-50 text-sky-700 font-semibold shadow-2xs'
                          : 'text-gray-600 hover:text-sky-600 hover:bg-gray-50'
                      }`}
                    >
                      Dashboard
                    </Link>
                    <Link
                      to="/tickets/new"
                      className={`px-3.5 py-2 rounded-xl text-sm font-medium transition flex items-center gap-1.5 ${
                        isActive('/tickets/new')
                          ? 'bg-sky-50 text-sky-700 font-semibold shadow-2xs'
                          : 'text-gray-600 hover:text-sky-600 hover:bg-gray-50'
                      }`}
                    >
                      <Sparkles className="w-3.5 h-3.5 text-sky-500" />
                      New Support Ticket
                    </Link>
                  </>
                ) : (
                  <>
                    <Link
                      to="/staff"
                      className={`px-3.5 py-2 rounded-xl text-sm font-medium transition flex items-center gap-1.5 ${
                        isActive('/staff')
                          ? 'bg-sky-50 text-sky-700 font-semibold shadow-2xs'
                          : 'text-gray-600 hover:text-sky-600 hover:bg-gray-50'
                      }`}
                    >
                      <LifeBuoy className="w-4 h-4" />
                      Support Inbox
                    </Link>
                    <Link
                      to="/staff/escalations"
                      className={`px-3.5 py-2 rounded-xl text-sm font-medium transition flex items-center gap-1.5 ${
                        isActive('/staff/escalations')
                          ? 'bg-rose-50 text-rose-700 font-semibold shadow-2xs'
                          : 'text-gray-600 hover:text-rose-600 hover:bg-rose-50/50'
                      }`}
                    >
                      <ShieldAlert className="w-4 h-4 text-rose-500" />
                      Escalations Queue
                    </Link>
                  </>
                )}
              </div>
            )}
          </div>

          {/* Desktop Right Side: User Profile & Actions */}
          <div className="hidden md:flex items-center gap-4">
            {user ? (
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <p className="text-sm font-semibold text-gray-800">{user.name}</p>
                  <span className={`inline-block text-[11px] font-semibold uppercase px-2 py-0.5 rounded-full ${
                    user.role === 'admin'
                      ? 'bg-purple-100 text-purple-800'
                      : user.role === 'agent'
                      ? 'bg-blue-100 text-blue-800'
                      : 'bg-emerald-100 text-emerald-800'
                  }`}>
                    {user.role}
                  </span>
                </div>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1 text-sm text-gray-600 hover:text-rose-600 px-3 py-1.5 rounded-lg border border-gray-200 hover:border-rose-200 hover:bg-rose-50 transition"
                  title="Sign out (client-side discard)"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <Link
                  to="/login"
                  className="text-sm font-medium text-gray-700 hover:text-sky-600 px-3 py-1.5"
                >
                  Log In
                </Link>
                <Link
                  to="/register"
                  className="text-sm font-medium bg-sky-600 hover:bg-sky-700 text-white px-4 py-2 rounded-lg transition shadow-sm"
                >
                  Register
                </Link>
              </div>
            )}
          </div>

          {/* Mobile menu button */}
          <div className="flex items-center md:hidden">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 rounded-md text-gray-600 hover:text-gray-900 focus:outline-none"
              aria-label="Toggle menu"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile menu dropdown */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-200 bg-white px-4 pt-2 pb-4 space-y-2">
          {user ? (
            <>
              <div className="py-2 border-b border-gray-100 mb-2">
                <p className="text-sm font-semibold text-gray-800">{user.name}</p>
                <p className="text-xs text-gray-500">{user.email} ({user.role})</p>
              </div>

              {!isStaff ? (
                <>
                  <Link
                    to="/"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-3 py-2 rounded-md text-base font-medium text-gray-700 hover:bg-gray-50"
                  >
                    Dashboard
                  </Link>
                  <Link
                    to="/tickets/new"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-3 py-2 rounded-md text-base font-medium text-gray-700 hover:bg-gray-50"
                  >
                    New Support Ticket
                  </Link>
                </>
              ) : (
                <>
                  <Link
                    to="/staff"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-3 py-2 rounded-md text-base font-medium text-gray-700 hover:bg-gray-50"
                  >
                    Support Inbox
                  </Link>
                  <Link
                    to="/staff/escalations"
                    onClick={() => setMobileMenuOpen(false)}
                    className="block px-3 py-2 rounded-md text-base font-medium text-gray-700 hover:bg-gray-50"
                  >
                    Escalations Queue
                  </Link>
                </>
              )}

              <button
                onClick={() => {
                  setMobileMenuOpen(false)
                  handleLogout()
                }}
                className="w-full text-left mt-3 flex items-center gap-2 px-3 py-2 rounded-md text-base font-medium text-rose-600 hover:bg-rose-50"
              >
                <LogOut className="w-4 h-4" />
                <span>Logout</span>
              </button>
            </>
          ) : (
            <div className="pt-2 space-y-2">
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="block w-full text-center py-2 px-4 border border-gray-300 rounded-md font-medium text-gray-700"
              >
                Log In
              </Link>
              <Link
                to="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="block w-full text-center py-2 px-4 bg-sky-600 text-white rounded-md font-medium"
              >
                Register
              </Link>
            </div>
          )}
        </div>
      )}
    </nav>
  )
}
