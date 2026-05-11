import { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import * as projectsApi from '../api/projects'
import type { Project } from '../types/project'
import ProgressBar from '../components/ProgressBar'
import Pagination from '../components/Pagination'
import { ROUTES } from '../router'

export default function AnnotatorTaskListPage() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    projectsApi.getProjects({ page, page_size: 20, status: 'active' }, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setProjects(res.items || [])
          setTotalPages(res.total_pages || 1)
        }
      })
      .catch((err: any) => {
        if (!controller.signal.aborted) {
          setError(err.displayMessage || err.message || '加载任务列表失败')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      })
    return () => { controller.abort() }
  }, [page])

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>可标注任务</h2>
      {error && (
        <div role="alert" style={{ marginBottom: 16, padding: '10px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', fontSize: 13 }}>
          {error}
        </div>
      )}
      {loading ? (
        <div role="status" style={{ textAlign: 'center', padding: 48, color: '#999' }}>加载中...</div>
      ) : projects.length === 0 ? (
        <div role="status" style={{ textAlign: 'center', padding: 48, color: '#999' }}>暂无可标注项目</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
          {projects.map((p) => (
            <div
              key={p.id}
              onClick={() => navigate(ROUTES.ANNOTATOR_WORKSPACE(p.id))}
              style={{
                background: '#fff',
                border: '1px solid #e8e8e8',
                borderRadius: 8,
                padding: 24,
                cursor: 'pointer',
                transition: 'box-shadow 0.2s',
              }}
              onMouseEnter={(e) => (e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.08)')}
              onMouseLeave={(e) => (e.currentTarget.style.boxShadow = 'none')}
            >
              <h3 style={{ margin: '0 0 8px', fontSize: 18, color: '#333' }}>{p.name}</h3>
              {p.description && <p style={{ margin: '0 0 16px', fontSize: 13, color: '#999', lineHeight: 1.5 }}>{p.description}</p>}
              <div style={{ fontSize: 13, color: '#666', marginBottom: 4 }}>
                我的进度: {p.my_completed ?? 0} / {p.total_items}
              </div>
              <div style={{ fontSize: 12, color: '#999', marginBottom: 8 }}>
                项目完成: {p.completed_items} / {p.total_items}
              </div>
              <ProgressBar percent={p.my_progress ?? 0} height={6} />
              <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
                {(p.my_completed ?? 0) < p.total_items ? (
                  <button
                    onClick={(e) => { e.stopPropagation(); navigate(ROUTES.ANNOTATOR_WORKSPACE(p.id)) }}
                    style={smallBtn}
                  >
                    开始标注
                  </button>
                ) : (
                  <span style={{ padding: '2px 10px', fontSize: 12, color: '#52c41a', lineHeight: '22px' }}>已完成</span>
                )}
                <button
                  onClick={(e) => { e.stopPropagation(); navigate(ROUTES.ANNOTATOR_HISTORY(p.id)) }}
                  style={smallBtn}
                >
                  标注历史
                </button>
                <button
                  onClick={(e) => { e.stopPropagation(); navigate(ROUTES.ANNOTATOR_STATS(p.id)) }}
                  style={smallBtn}
                >
                  统计
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
      <Pagination page={page} totalPages={totalPages} onChange={setPage} />
    </div>
  )
}

const smallBtn: React.CSSProperties = {
  padding: '2px 10px',
  border: '1px solid #d9d9d9',
  borderRadius: 4,
  background: '#fff',
  cursor: 'pointer',
  fontSize: 12,
}
