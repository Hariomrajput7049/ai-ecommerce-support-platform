import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { request, ApiException } from '../api/client'
import { ErrorMessage } from '../components/ErrorMessage'
import { LoadingSpinner } from '../components/LoadingSpinner'
import { LogIn, KeyRound, Eye, EyeOff, Sparkles, ShieldCheck, Zap, ArrowRight } from 'lucide-react'
import type { User } from '../types'

export const Login: React.FC = () => {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState<{ message: string; code?: string } | null>(null)
  const [loading, setLoading] = useState(false)

  const { login } = useAuth()
  const navigate = useNavigate()

  const performLogin = async (loginEmail: string, loginPassword: string) => {
    setError(null)
    if (!loginEmail || !loginPassword) {
      setError({ message: 'Please enter both email and password.' })
      return
    }

    setLoading(true)
    try {
      const tokenRes = await request<{ access_token: string; token_type: string }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: loginEmail, password: loginPassword }),
      })

      localStorage.setItem('auth_token', tokenRes.access_token)
      const userRes = await request<User>('/auth/me', {
        headers: { Authorization: `Bearer ${tokenRes.access_token}` },
      })

      login(tokenRes.access_token, userRes)

      if (userRes.role === 'agent' || userRes.role === 'admin') {
        navigate('/staff')
      } else {
        navigate('/')
      }
    } catch (err: any) {
      if (err instanceof ApiException) {
        setError({ message: err.message, code: err.code })
      } else {
        setError({ message: 'Login failed. Please check your network and credentials.' })
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await performLogin(email, password)
  }

  const handleOneClickDemo = async (demoEmail: string, demoPassword: string) => {
    setEmail(demoEmail)
    setPassword(demoPassword)
    await performLogin(demoEmail, demoPassword)
  }

  return (
    <div className="min-h-[88vh] flex items-center justify-center px-4 py-10">
      <div className="max-w-4xl w-full grid grid-cols-1 md:grid-cols-2 bg-white rounded-3xl shadow-xl border border-gray-200/80 overflow-hidden">
        {/* Left Feature Showcase */}
        <div className="hidden md:flex flex-col justify-between p-8 bg-gradient-to-br from-sky-600 via-indigo-600 to-indigo-800 text-white">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 backdrop-blur-xs text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              AI Support Platform
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight mt-6 leading-tight">
              Smart Support, Instant Resolutions.
            </h1>
            <p className="text-sky-100 text-sm mt-3 leading-relaxed">
              Chat with our AI Support Specialist, link orders in one click, verify return windows, and get instant refunds or replacements.
            </p>
          </div>

          <div className="space-y-3 pt-6">
            <div className="flex items-start gap-3 bg-white/10 backdrop-blur-xs p-3 rounded-2xl">
              <Zap className="w-5 h-5 text-amber-300 flex-shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold">Automated Eligibility & Refunds</div>
                <div className="text-[11px] text-sky-100">Instant processing under ₹5,000 with COD UPI/Bank Transfer support.</div>
              </div>
            </div>
            <div className="flex items-start gap-3 bg-white/10 backdrop-blur-xs p-3 rounded-2xl">
              <ShieldCheck className="w-5 h-5 text-emerald-300 flex-shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold">Staff Escalation Queue</div>
                <div className="text-[11px] text-sky-100">High-value claims routed to human supervisors with 48h SLA.</div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Sign-In Card */}
        <div className="p-8 space-y-6">
          <div>
            <div className="w-11 h-11 bg-sky-100 text-sky-600 rounded-2xl flex items-center justify-center mb-3">
              <LogIn className="w-5 h-5" />
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-gray-900">
              Sign in to your account
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              New here?{' '}
              <Link to="/register" className="font-semibold text-sky-600 hover:text-sky-500">
                Create a customer account →
              </Link>
            </p>
          </div>

          {/* 1-Click Demo Login Cards */}
          <div className="p-3.5 bg-slate-50 border border-slate-200 rounded-2xl text-xs space-y-2">
            <p className="font-semibold text-gray-700 flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <KeyRound className="w-3.5 h-3.5 text-sky-600" />
                1-Click Demo Sign In:
              </span>
              <span className="text-[10px] text-gray-400">Auto-logs in</span>
            </p>
            <div className="grid grid-cols-2 gap-2">
              {[
                { label: '👤 Aarav (Customer)', email: 'customer1@example.com' },
                { label: '👤 Priya (Customer)', email: 'customer2@example.com' },
                { label: '🛠️ Support Agent', email: 'agent@example.com' },
                { label: '👑 Administrator', email: 'admin@example.com' },
              ].map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  disabled={loading}
                  onClick={() => handleOneClickDemo(acc.email, 'Password123!')}
                  className="text-left px-2.5 py-2 bg-white border border-gray-200 rounded-xl hover:border-sky-400 hover:bg-sky-50/50 hover:text-sky-700 font-medium transition-all flex items-center justify-between group disabled:opacity-50"
                >
                  <span className="truncate">{acc.label}</span>
                  <ArrowRight className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0" />
                </button>
              ))}
            </div>
          </div>

          {error && <ErrorMessage message={error.message} code={error.code} />}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div>
              <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-3.5 py-2.5 border border-gray-300 rounded-xl shadow-2xs focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3.5 py-2.5 pr-10 border border-gray-300 rounded-xl shadow-2xs focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-2.5 text-gray-400 hover:text-gray-600"
                  title={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex justify-center items-center gap-2 py-2.5 px-4 rounded-xl shadow-sm text-sm font-semibold text-white bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-sky-500 disabled:opacity-50 transition-all"
            >
              {loading ? <LoadingSpinner size="sm" message="" /> : 'Sign In'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
