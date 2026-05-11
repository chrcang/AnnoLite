import { useState } from 'react'
import { Navigate, useSearchParams } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { getRoleHomeRoute } from '../router'
import './LoginPage.css'

export default function LoginPage() {
  const [searchParams] = useSearchParams()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPwd, setShowPwd] = useState(false)
  const { login, loading, error, isAuthenticated, user } = useAuthStore()
  const expired = searchParams.get('expired') === '1'

  if (isAuthenticated && user) {
    return <Navigate to={getRoleHomeRoute(user.role)} replace />
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username.trim() || !password.trim()) return
    try { await login(username, password) } catch { /* shown via store */ }
  }

  const ok = username.trim() && password.trim() && !loading

  return (
    <>
      <div className="lp">
        <div className="lp-card">
          {/* ── Header ── */}
          <div className="lp-header">
            <div className="lp-logo">
              <svg width="22" height="22" viewBox="0 0 28 28" fill="none">
                <path d="M6 14h4l3-7 4 14 3-7h2" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <h1 className="lp-title">AnnoLite</h1>
            <p className="lp-sub">简易数据标注工作台</p>
          </div>

          {/* ── Alert banners ── */}
          {expired && (
            <div role="alert" className="lp-alert lp-alert--warn">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.3" /><path d="M8 5v3.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" /><circle cx="8" cy="10.8" r=".7" fill="currentColor" /></svg>
              <span>登录已过期，请重新登录</span>
            </div>
          )}
          {error && (
            <div role="alert" className="lp-alert lp-alert--err">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.3" /><path d="M8 5v3.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" /><circle cx="8" cy="10.8" r=".7" fill="currentColor" /></svg>
              <span>{error}</span>
            </div>
          )}

          {/* ── Form ── */}
          <form onSubmit={handleSubmit} className="lp-form">
            <label className="lp-label" htmlFor="lp-u">用户名</label>
            <input
              id="lp-u"
              type="text"
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="请输入用户名"
              autoComplete="username"
              autoFocus
              className="lp-input"
            />

            <label className="lp-label" htmlFor="lp-p">密码</label>
            <div className="lp-pwd-wrap">
              <input
                id="lp-p"
                type={showPwd ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="请输入密码"
                autoComplete="current-password"
                className="lp-input"
              />
              <button type="button" className="lp-eye" tabIndex={-1} onClick={() => setShowPwd(v => !v)} aria-label={showPwd ? '隐藏' : '显示'}>
                {showPwd
                  ? <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                  : <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                }
              </button>
            </div>

            <button type="submit" className="lp-btn" disabled={!ok}>
              {loading ? <><span className="lp-spin" />登录中…</> : '登录'}
            </button>
          </form>
        </div>

        <p className="lp-foot">© {new Date().getFullYear()} AnnoLite</p>
      </div>
    </>
  )
}
