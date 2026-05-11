import { useCallback, useEffect, useState, useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import * as projectsApi from '../api/projects'
import type { Project } from '../types/project'
import { STATUS_MAP } from '../utils/format'
import { ROUTES } from '../router'

export default function AdminProjectListPage() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [status, setStatus] = useState('')
  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const debounceTimer = useRef<ReturnType<typeof setTimeout>>()
  const abortRef = useRef<AbortController | null>(null)
  const [error, setError] = useState('')
  const [statusError, setStatusError] = useState('')
  const [exportingId, setExportingId] = useState<number | null>(null)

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
      const res = await projectsApi.getProjects({ page, page_size: 20, status: status || undefined, keyword: (kw ?? debouncedKeyword) || undefined }, controller.signal)
      if (!controller.signal.aborted) {
        setProjects(res.items || [])
        setTotalPages(res.total_pages || 1)
      }
    } catch (err: any) {
      if (!controller.signal.aborted) {
        setError(err.displayMessage || err.message || '加载项目列表失败')
      }
    }
    if (!controller.signal.aborted) {
      setLoading(false)
    }
  }, [page, status, debouncedKeyword])

  useEffect(() => { fetchData() }, [fetchData])

  const STATUS_LABELS: Record<string, string> = { active: '激活', paused: '暂停', completed: '完成', archived: '归档' }

  const handleStatusChange = async (id: number, newStatus: string) => {
    if (newStatus === 'completed' || newStatus === 'archived') {
      if (!window.confirm(`确定要${STATUS_LABELS[newStatus] || newStatus}此项目吗？`)) return
    }
    setStatusError('')
    try {
      await projectsApi.updateProjectStatus(id, newStatus)
      fetchData()
    } catch (err: any) {
      setStatusError(err.displayMessage || err.message || '操作失败')
    }
  }

  const handleExport = async (projectId: number) => {
    setExportingId(projectId)
    try {
      const blob = await projectsApi.exportAnnotations(projectId)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `annotations_project_${projectId}.csv`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err: any) {
      setStatusError(err.displayMessage || err.message || '导出失败')
    }
    setExportingId(null)
  }

  const badge: Record<string, { bg: string; fg: string }> = {
    draft:     { bg: '#f1f5f9', fg: '#475569' },
    active:    { bg: '#eef2ff', fg: '#4338ca' },
    paused:    { bg: '#fefce8', fg: '#a16207' },
    completed: { bg: '#f0fdf4', fg: '#166534' },
    archived:  { bg: '#f5f5f4', fg: '#57534e' },
  }

  const actions: Record<string, { label: string; next: string }[]> = {
    draft:     [{ label: '激活', next: 'active' }],
    active:    [{ label: '暂停', next: 'paused' }, { label: '完成', next: 'completed' }],
    paused:    [{ label: '恢复', next: 'active' }],
    completed: [{ label: '归档', next: 'archived' }],
    archived:  [],
  }

  const alert = error || statusError

  return (
    <>
      <style>{`
        @keyframes mi-spin { to { transform: rotate(360deg) } }

        .mi { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; }

        .mi-title {
          font-size: 32px; font-weight: 800; color: #0f172a;
          margin: 0 0 24px; letter-spacing: -.03em;
          padding: 0 4px;
        }

        .mi-card {
          background: #fff;
          border-radius: 14px;
          box-shadow: 0 1px 3px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.06);
          overflow: hidden;
          margin-bottom: 16px;
        }

        /* search bar inside card */
        .mi-search-row {
          display: flex; align-items: center; gap: 10px;
          padding: 14px 20px;
          border-bottom: 1px solid #f1f5f9;
        }
        .mi-search {
          position: relative; flex: 1;
        }
        .mi-search svg {
          position: absolute; left: 10px; top: 50%;
          transform: translateY(-50%); pointer-events: none;
        }
        .mi-search input {
          width: 100%; padding: 9px 12px 9px 32px;
          border: none; border-radius: 10px;
          background: #f1f5f9;
          font-size: 14px; color: #0f172a;
          outline: none; box-sizing: border-box;
          transition: background .15s;
        }
        .mi-search input::placeholder { color: #94a3b8; }
        .mi-search input:focus { background: #eef2ff; }
        .mi-filter-btn {
          flex-shrink: 0;
          padding: 8px 14px; border: none; border-radius: 10px;
          background: #f1f5f9; font-size: 13px; color: #475569;
          cursor: pointer; display: flex; align-items: center; gap: 5px;
          transition: background .15s;
        }
        .mi-filter-btn:hover { background: #e2e8f0; }
        .mi-filter-btn.active { background: #eef2ff; color: #4338ca; }

        /* project rows */
        .mi-item {
          display: flex; align-items: center; gap: 14px;
          padding: 14px 20px;
          border-bottom: 1px solid #f8fafc;
          cursor: pointer;
          color: inherit;
          text-decoration: none;
          transition: background .1s;
        }
        .mi-item:last-child { border-bottom: none; }
        .mi-item:hover { background: #fafbfd; }
        .mi-item:active { background: #f1f5f9; }
        .mi-item:focus-visible {
          outline: 2px solid #6366f1;
          outline-offset: -2px;
          background: #eef2ff;
        }

        .mi-item-main { flex: 1; min-width: 0; }
        .mi-item-name {
          font-size: 15px; font-weight: 600; color: #0f172a;
          margin: 0; white-space: nowrap;
          overflow: hidden; text-overflow: ellipsis;
        }
        .mi-item-sub {
          display: flex; align-items: center; gap: 8px;
          margin-top: 3px;
        }
        .mi-item-count {
          font-size: 12px; color: #94a3b8;
        }

        .mi-badge {
          padding: 2px 10px; border-radius: 999px;
          font-size: 12px; font-weight: 500; white-space: nowrap;
          flex-shrink: 0;
        }

        .mi-prog {
          display: flex; align-items: center; gap: 6px;
          flex-shrink: 0; width: 100px;
        }
        .mi-prog-bg {
          flex: 1; height: 4px; background: #f1f5f9;
          border-radius: 2px; overflow: hidden;
        }
        .mi-prog-fg {
          height: 100%; border-radius: 2px;
          transition: width .3s;
        }
        .mi-prog-txt {
          font-size: 12px; color: #94a3b8;
          min-width: 32px; text-align: right;
          font-variant-numeric: tabular-nums;
        }

        .mi-chevron {
          flex-shrink: 0; color: #cbd5e1;
          display: flex; align-items: center;
        }

        /* action row */
        .mi-actions-row {
          display: flex; align-items: center; gap: 6px;
          padding: 10px 20px;
          border-top: 1px solid #f1f5f9;
          background: #fafbfd;
          flex-wrap: wrap;
        }
        .mi-act-btn {
          padding: 5px 14px; border: none; border-radius: 8px;
          font-size: 12px; font-weight: 500;
          cursor: pointer; transition: background .15s;
        }
        .mi-act-btn--ghost {
          background: #fff; color: #475569; border: 1px solid #e2e8f0;
        }
        .mi-act-btn--ghost:hover { border-color: #c7d2fe; color: #4f46e5; }
        .mi-act-btn--fill {
          background: #eef2ff; color: #4338ca;
        }
        .mi-act-btn--fill:hover { background: #e0e7ff; }

        /* create button */
        .mi-create {
          display: flex; align-items: center; justify-content: center; gap: 6px;
          padding: 12px 0; margin-bottom: 20px;
          border: 1.5px dashed #c7d2fe; border-radius: 14px;
          background: #fff; color: #4f46e5;
          font-size: 14px; font-weight: 600;
          cursor: pointer; width: 100%;
          transition: background .15s, border-color .15s;
        }
        .mi-create:hover { background: #eef2ff; border-color: #6366f1; }

        .mi-err {
          display: flex; align-items: center; justify-content: space-between;
          padding: 11px 16px; margin-bottom: 14px;
          background: #fef2f2; border-radius: 10px;
          color: #991b1b; font-size: 13px;
        }
        .mi-err button {
          background: none; border: none; color: #991b1b;
          font-size: 16px; cursor: pointer; opacity: .5;
        }
        .mi-err button:hover { opacity: 1; }

        .mi-empty {
          display: flex; flex-direction: column; align-items: center;
          padding: 60px 20px; color: #94a3b8; gap: 6px;
        }
        .mi-empty p { margin: 0; font-size: 14px; }
        .mi-spin {
          display: inline-block; width: 20px; height: 20px;
          border: 2.5px solid #e2e8f0; border-top-color: #6366f1;
          border-radius: 50%; animation: mi-spin .7s linear infinite;
        }
        .mi-loading { display: flex; justify-content: center; padding: 48px 0; }

        .mi-pager {
          display: flex; align-items: center; justify-content: center;
          gap: 10px; padding: 8px 0;
        }
        .mi-pager button {
          padding: 6px 16px; border: none; border-radius: 8px;
          background: #f1f5f9; font-size: 13px; color: #334155;
          cursor: pointer; transition: background .15s;
        }
        .mi-pager button:hover:not(:disabled) { background: #e2e8f0; }
        .mi-pager button:disabled { opacity: .35; cursor: not-allowed; }
        .mi-pager span { font-size: 13px; color: #94a3b8; }

        @media (max-width: 640px) {
          .mi-title { font-size: 26px; }
          .mi-prog { display: none; }
          .mi-item { padding: 12px 16px; }
          .mi-search-row { padding: 12px 16px; }
        }
      `}</style>

      <div className="mi">
        <h1 className="mi-title">项目管理</h1>

        {/* create */}
        <button className="mi-create" onClick={() => navigate(ROUTES.ADMIN_PROJECT_NEW)}>
          <svg width="15" height="15" viewBox="0 0 16 16" fill="none"><path d="M8 3v10M3 8h10" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>
          创建新项目
        </button>

        {/* error */}
        {alert && (
          <div role="alert" className="mi-err">
            <span>{alert}</span>
            <button onClick={() => { setError(''); setStatusError('') }}>&times;</button>
          </div>
        )}

        {/* list card */}
        <div className="mi-card">
          <div className="mi-search-row">
            <div className="mi-search">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2" strokeLinecap="round"><circle cx="11" cy="11" r="7" /><path d="M21 21l-4.35-4.35" /></svg>
              <input placeholder="搜索项目…" value={keyword} onChange={e => setKeyword(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') { clearTimeout(debounceTimer.current); setDebouncedKeyword(keyword); fetchData(keyword) } }} />
            </div>
            <button className={`mi-filter-btn${status ? ' active' : ''}`} onClick={() => {
              const all = ['', 'draft', 'active', 'paused', 'completed', 'archived']
              const idx = all.indexOf(status)
              setStatus(all[(idx + 1) % all.length])
              setPage(1)
            }}>
              {status ? STATUS_MAP[status] : '全部'}
              <svg width="10" height="10" viewBox="0 0 10 6" fill="none"><path d="M1 1l4 4 4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </button>
          </div>

          {loading ? (
            <div className="mi-loading"><span className="mi-spin" /></div>
          ) : projects.length === 0 ? (
            <div className="mi-empty">
              <p>暂无项目</p>
            </div>
          ) : (
            projects.map(p => {
              const bc = badge[p.status] || badge.draft
              const pct = Math.min(100, Math.max(0, p.progress > 1 ? p.progress : p.progress * 100))
              const acts = actions[p.status] || []

              return (
                <div key={p.id}>
                  <Link className="mi-item" to={ROUTES.ADMIN_PROJECT_DETAIL(p.id)}>
                    <div className="mi-item-main">
                      <p className="mi-item-name">{p.name}</p>
                      <div className="mi-item-sub">
                        <span className="mi-badge" style={{ background: bc.bg, color: bc.fg }}>{STATUS_MAP[p.status]}</span>
                        <span className="mi-item-count">{p.total_items} 条文本</span>
                      </div>
                    </div>
                    <div className="mi-prog">
                      <div className="mi-prog-bg">
                        <div className="mi-prog-fg" style={{ width: `${pct}%`, background: pct >= 100 ? '#22c55e' : '#6366f1' }} />
                      </div>
                      <span className="mi-prog-txt">{pct.toFixed(0)}%</span>
                    </div>
                    <div className="mi-chevron">
                      <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M6 3l5 5-5 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" /></svg>
                    </div>
                  </Link>
                  {acts.length > 0 && (
                    <div className="mi-actions-row" onClick={e => e.stopPropagation()}>
                      <button className="mi-act-btn mi-act-btn--ghost" onClick={() => navigate(ROUTES.ADMIN_PROJECT_UPLOAD(p.id))}>上传</button>
                      <button className="mi-act-btn mi-act-btn--ghost" onClick={() => navigate(ROUTES.ADMIN_PROJECT_STATS(p.id))}>统计</button>
                      <button className="mi-act-btn mi-act-btn--ghost" disabled={exportingId === p.id} onClick={() => handleExport(p.id)}>{exportingId === p.id ? '导出中...' : '导出'}</button>
                      {acts.map(a => (
                        <button key={a.next} className="mi-act-btn mi-act-btn--fill" onClick={() => handleStatusChange(p.id, a.next)}>{a.label}</button>
                      ))}
                    </div>
                  )}
                </div>
              )
            })
          )}
        </div>

        {/* pager */}
        {totalPages > 1 && (
          <div className="mi-pager">
            <button disabled={page <= 1} onClick={() => setPage(page - 1)}>上一页</button>
            <span>{page} / {totalPages}</span>
            <button disabled={page >= totalPages} onClick={() => setPage(page + 1)}>下一页</button>
          </div>
        )}
      </div>
    </>
  )
}
