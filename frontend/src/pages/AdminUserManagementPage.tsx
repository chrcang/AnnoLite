import { useCallback, useEffect, useState, useRef } from 'react'
import * as usersApi from '../api/users'
import type { UserItem, UserCreateParams } from '../types/user'
import Pagination from '../components/Pagination'

const ROLE_OPTIONS = [
  { value: '', label: '全部角色' },
  { value: 'admin', label: '管理员' },
  { value: 'annotator', label: '标注员' },
]

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(',')

export default function AdminUserManagementPage() {
  const [users, setUsers] = useState<UserItem[]>([])
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [role, setRole] = useState('')
  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const debounceTimer = useRef<ReturnType<typeof setTimeout>>()
  const abortRef = useRef<AbortController | null>(null)
  const [error, setError] = useState('')
  const [statusError, setStatusError] = useState('')

  // Create user dialog state
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState<UserCreateParams>({ username: '', password: '', display_name: '', role: 'annotator' })
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState('')
  const modalRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    clearTimeout(debounceTimer.current)
    debounceTimer.current = setTimeout(() => setDebouncedKeyword(keyword), 300)
    return () => clearTimeout(debounceTimer.current)
  }, [keyword])

  useEffect(() => { setPage(1) }, [debouncedKeyword])

  const fetchData = useCallback(async (kw?: string) => {
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    try {
      const res = await usersApi.getUsers({ page, page_size: 20, role: role || undefined, keyword: (kw ?? debouncedKeyword) || undefined }, controller.signal)
      if (!controller.signal.aborted) {
        setUsers(res.items || [])
        setTotalPages(res.total_pages || 1)
      }
    } catch (err: any) {
      if (!controller.signal.aborted) {
        setError(err.displayMessage || err.message || '加载用户列表失败')
      }
    }
    if (!controller.signal.aborted) {
      setLoading(false)
    }
  }, [page, role, debouncedKeyword])

  useEffect(() => { fetchData() }, [fetchData])

  // Keep keyboard focus inside the create user dialog while it is open.
  useEffect(() => {
    if (!showCreate) return
    const previouslyFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null

    const getFocusableElements = () => {
      const modal = modalRef.current
      if (!modal) return []
      return Array.from(modal.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR))
        .filter((el) => el.tabIndex >= 0 && !el.hasAttribute('disabled') && el.getAttribute('aria-hidden') !== 'true')
    }

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        setShowCreate(false)
        return
      }
      if (e.key !== 'Tab') return

      const modal = modalRef.current
      if (!modal) return
      const focusableElements = getFocusableElements()
      if (focusableElements.length === 0) {
        e.preventDefault()
        modal.focus()
        return
      }

      const firstElement = focusableElements[0]
      const lastElement = focusableElements[focusableElements.length - 1]
      const activeElement = document.activeElement

      if (!modal.contains(activeElement)) {
        e.preventDefault()
        firstElement.focus()
        return
      }

      if (e.shiftKey && activeElement === firstElement) {
        e.preventDefault()
        lastElement.focus()
        return
      }

      if (!e.shiftKey && activeElement === lastElement) {
        e.preventDefault()
        firstElement.focus()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    setTimeout(() => {
      const firstElement = getFocusableElements()[0]
      ;(firstElement ?? modalRef.current)?.focus()
    }, 0)

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      if (previouslyFocused && document.contains(previouslyFocused)) {
        previouslyFocused.focus()
      }
    }
  }, [showCreate])

  const handleToggleActive = async (user: UserItem) => {
    setStatusError('')
    try {
      await usersApi.updateUserStatus(user.id, !user.is_active)
      fetchData()
    } catch (err: any) {
      setStatusError(err.displayMessage || err.message || '操作失败')
    }
  }

  const handleCreate = async () => {
    setCreateError('')
    if (!form.username.trim()) { setCreateError('用户名不能为空'); return }
    if (form.password.length < 8) { setCreateError('密码至少 8 位'); return }
    setCreating(true)
    try {
      await usersApi.createUser(form)
      setShowCreate(false)
      setForm({ username: '', password: '', display_name: '', role: 'annotator' })
      setPage(1)
      fetchData()
    } catch (err: any) {
      setCreateError(err.displayMessage || err.message || '创建失败')
    }
    setCreating(false)
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h2 style={{ margin: 0 }}>用户管理</h2>
        <button onClick={() => { setCreateError(''); setShowCreate(true) }} style={primaryBtn}>创建用户</button>
      </div>

      <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
        <input
          placeholder="搜索用户名/显示名..."
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') { clearTimeout(debounceTimer.current); setDebouncedKeyword(keyword); fetchData(keyword) } }}
          style={{ ...inputStyle, width: 240 }}
        />
        <select value={role} onChange={(e) => { setRole(e.target.value); setPage(1) }} style={inputStyle}>
          {ROLE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </div>

      {error && (
        <div role="alert" style={{ marginBottom: 16, padding: '10px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', fontSize: 13 }}>
          {error}
        </div>
      )}
      {statusError && (
        <div role="alert" style={{ marginBottom: 16, padding: '10px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', fontSize: 13 }}>
          {statusError}
        </div>
      )}

      <div style={{ background: '#fff', borderRadius: 8, overflow: 'hidden', border: '1px solid #e8e8e8' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ background: '#fafafa' }}>
              <th style={thStyle}>用户名</th>
              <th style={thStyle}>显示名</th>
              <th style={thStyle}>角色</th>
              <th style={thStyle}>状态</th>
              <th style={thStyle}>操作</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} style={{ textAlign: 'center', padding: 32, color: '#999' }}>加载中...</td></tr>
            ) : users.length === 0 ? (
              <tr><td colSpan={5} style={{ textAlign: 'center', padding: 32, color: '#999' }}>暂无用户</td></tr>
            ) : users.map((u) => (
              <tr key={u.id} style={{ borderBottom: '1px solid #f0f0f0' }}>
                <td style={tdStyle}>{u.username}</td>
                <td style={tdStyle}>{u.display_name || '-'}</td>
                <td style={tdStyle}>
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: 4,
                    fontSize: 12,
                    background: u.role === 'admin' ? '#fff1f0' : '#e6f7ff',
                    color: u.role === 'admin' ? '#ff4d4f' : '#1890ff',
                  }}>
                    {u.role === 'admin' ? '管理员' : '标注员'}
                  </span>
                </td>
                <td style={tdStyle}>
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: 4,
                    fontSize: 12,
                    background: u.is_active ? '#f6ffed' : '#f5f5f5',
                    color: u.is_active ? '#52c41a' : '#999',
                  }}>
                    {u.is_active ? '启用' : '停用'}
                  </span>
                </td>
                <td style={tdStyle}>
                  <button
                    onClick={() => handleToggleActive(u)}
                    style={smallBtn}
                  >
                    {u.is_active ? '停用' : '启用'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination page={page} totalPages={totalPages} onChange={setPage} />

      {showCreate && (
        <div style={overlayStyle} onClick={() => setShowCreate(false)}>
          <div
            ref={modalRef}
            role="dialog"
            aria-modal="true"
            aria-label="Create user"
            tabIndex={-1}
            style={modalStyle}
            onClick={(e) => e.stopPropagation()}
          >
            <h3 style={{ margin: '0 0 20px', fontSize: 16 }}>创建用户</h3>
            <div style={{ marginBottom: 12 }}>
              <label style={labelStyle}>用户名 *</label>
              <input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} style={inputStyle} placeholder="请输入用户名" />
            </div>
            <div style={{ marginBottom: 12 }}>
              <label style={labelStyle}>密码 *</label>
              <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} style={inputStyle} placeholder="至少 8 位" />
            </div>
            <div style={{ marginBottom: 12 }}>
              <label style={labelStyle}>显示名</label>
              <input value={form.display_name || ''} onChange={(e) => setForm({ ...form, display_name: e.target.value })} style={inputStyle} placeholder="可选" />
            </div>
            <div style={{ marginBottom: 16 }}>
              <label style={labelStyle}>角色</label>
              <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as 'admin' | 'annotator' })} style={inputStyle}>
                <option value="annotator">标注员</option>
                <option value="admin">管理员</option>
              </select>
            </div>
            {createError && <div role="alert" style={{ color: '#ff4d4f', fontSize: 13, marginBottom: 12 }}>{createError}</div>}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
              <button onClick={() => setShowCreate(false)} style={smallBtn}>取消</button>
              <button onClick={handleCreate} disabled={creating} style={primaryBtn}>{creating ? '创建中...' : '确认创建'}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

const primaryBtn: React.CSSProperties = {
  padding: '6px 20px',
  background: '#1890ff',
  color: '#fff',
  border: 'none',
  borderRadius: 6,
  cursor: 'pointer',
  fontSize: 14,
}

const smallBtn: React.CSSProperties = {
  padding: '2px 10px',
  border: '1px solid #d9d9d9',
  borderRadius: 4,
  background: '#fff',
  cursor: 'pointer',
  fontSize: 12,
}

const inputStyle: React.CSSProperties = {
  padding: '6px 12px',
  border: '1px solid #d9d9d9',
  borderRadius: 6,
  fontSize: 14,
  outline: 'none',
  width: '100%',
  boxSizing: 'border-box',
}

const thStyle: React.CSSProperties = {
  padding: '12px 16px',
  textAlign: 'left',
  fontSize: 13,
  fontWeight: 600,
  color: '#555',
}

const tdStyle: React.CSSProperties = {
  padding: '12px 16px',
  fontSize: 14,
  color: '#333',
}

const labelStyle: React.CSSProperties = {
  display: 'block',
  fontSize: 13,
  color: '#555',
  marginBottom: 4,
}

const overlayStyle: React.CSSProperties = {
  position: 'fixed',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  background: 'rgba(0,0,0,0.5)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1000,
}

const modalStyle: React.CSSProperties = {
  background: '#fff',
  borderRadius: 8,
  padding: 24,
  width: 400,
  maxHeight: '80vh',
  overflow: 'auto',
}
