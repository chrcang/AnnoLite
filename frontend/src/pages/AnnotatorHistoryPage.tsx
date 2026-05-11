import { useEffect, useState, useRef, useCallback } from 'react'
import { useParams, Navigate } from 'react-router-dom'
import * as annotationsApi from '../api/annotations'
import * as projectsApi from '../api/projects'
import Pagination from '../components/Pagination'
import type { MyAnnotationItem } from '../types/annotation'
import { LABEL_OPTIONS } from '../types/annotation'
import { ROUTES } from '../router'

const LABEL_MAP: Record<string, string> = Object.fromEntries(LABEL_OPTIONS.map(o => [o.value, o.label]))
const LABEL_COLORS: Record<string, string> = Object.fromEntries(LABEL_OPTIONS.map(o => [o.value, o.color]))

export default function AnnotatorHistoryPage() {
  const { id } = useParams()
  const projectId = Number(id)

  const [projectName, setProjectName] = useState('')
  const [allowUpdate, setAllowUpdate] = useState(false)
  const [items, setItems] = useState<MyAnnotationItem[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [error, setError] = useState('')

  const [editId, setEditId] = useState<number | null>(null)
  const [editLabel, setEditLabel] = useState<string>('')
  const [saving, setSaving] = useState(false)

  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!id || isNaN(projectId)) return
    const controller = new AbortController()
    projectsApi.getProject(projectId, controller.signal)
      .then((res) => {
        setProjectName(res.name)
        setAllowUpdate(res.allow_update_annotation)
      })
      .catch((err: any) => {
        if (err?.name !== 'CanceledError') setError(err.displayMessage || err.message || '获取项目信息失败')
      })
    return () => controller.abort()
  }, [projectId, id])

  const fetchItems = useCallback(() => {
    if (!id || isNaN(projectId)) return
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    annotationsApi.getMyAnnotations(projectId, { page, page_size: 20 }, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setItems(res.items || [])
          setTotalPages(res.total_pages || 1)
        }
      })
      .catch((err: any) => {
        if (err?.name !== 'CanceledError' && !controller.signal.aborted) {
          setError(err.displayMessage || err.message || '加载标注历史失败')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
  }, [projectId, page, id])

  useEffect(() => { fetchItems() }, [fetchItems])

  const startEdit = (item: MyAnnotationItem) => {
    setEditId(item.annotation_id)
    setEditLabel(item.label)
  }

  const cancelEdit = () => {
    setEditId(null)
    setEditLabel('')
  }

  const saveEdit = async () => {
    if (editId === null || !editLabel) return
    setSaving(true)
    try {
      await annotationsApi.updateAnnotation(editId, { label: editLabel as 'positive' | 'negative' | 'neutral' })
      setEditId(null)
      setEditLabel('')
      fetchItems()
    } catch (err: any) {
      setError(err.displayMessage || err.message || '修改失败')
    }
    setSaving(false)
  }

  if (!id || isNaN(projectId)) return <Navigate to={ROUTES.ANNOTATOR_PROJECTS} replace />

  return (
    <>
      <style>{`
        .ah { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; }
        .ah-title { font-size: 22px; font-weight: 700; color: #0f172a; margin: 0 0 20px; letter-spacing: -.02em; }
        .ah-card {
          background: #fff; border-radius: 14px; overflow: hidden;
          box-shadow: 0 1px 3px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.06);
        }
        .ah-row {
          display: flex; align-items: center; gap: 14px;
          padding: 14px 20px;
          border-bottom: 1px solid #f1f5f9;
        }
        .ah-row:last-child { border-bottom: none; }
        .ah-row:hover { background: #fafbfd; }
        .ah-content { flex: 1; min-width: 0; font-size: 14px; color: #334155; line-height: 1.6; }
        .ah-badge {
          padding: 2px 10px; border-radius: 999px;
          font-size: 12px; font-weight: 500; color: #fff;
          flex-shrink: 0;
        }
        .ah-date { font-size: 13px; color: #94a3b8; flex-shrink: 0; white-space: nowrap; }
        .ah-edit-btn {
          padding: 4px 12px; border: 1px solid #e2e8f0; border-radius: 6px;
          background: #fff; font-size: 12px; color: #475569;
          cursor: pointer; flex-shrink: 0;
          transition: border-color .15s, color .15s;
        }
        .ah-edit-btn:hover { border-color: #6366f1; color: #4f46e5; }

        /* inline edit */
        .ah-edit-row {
          display: flex; align-items: center; gap: 10px;
          padding: 12px 20px;
          background: #f8fafc; border-bottom: 1px solid #f1f5f9;
        }
        .ah-edit-labels { display: flex; gap: 6px; flex: 1; }
        .ah-edit-opt {
          padding: 5px 14px; border: 1.5px solid #e2e8f0; border-radius: 8px;
          background: #fff; font-size: 13px; cursor: pointer;
          transition: border-color .15s, background .15s;
        }
        .ah-edit-opt:hover { border-color: #6366f1; }
        .ah-edit-opt.sel { border-color: #6366f1; background: #eef2ff; color: #4338ca; font-weight: 600; }
        .ah-save {
          padding: 5px 16px; border: none; border-radius: 8px;
          background: #4f46e5; color: #fff; font-size: 13px; font-weight: 600;
          cursor: pointer; transition: background .15s;
        }
        .ah-save:hover { background: #4338ca; }
        .ah-save:disabled { opacity: .5; cursor: not-allowed; }
        .ah-cancel {
          padding: 5px 12px; border: 1px solid #e2e8f0; border-radius: 8px;
          background: #fff; font-size: 13px; color: #64748b;
          cursor: pointer; transition: background .15s;
        }
        .ah-cancel:hover { background: #f1f5f9; }

        .ah-empty {
          display: flex; justify-content: center; padding: 48px 20px;
          color: #94a3b8; font-size: 14px;
        }
        .ah-err {
          display: flex; align-items: center; justify-content: space-between;
          padding: 10px 14px; margin-bottom: 16px;
          background: #fef2f2; border-radius: 10px;
          color: #991b1b; font-size: 13px;
        }
        .ah-err button { background: none; border: none; color: #991b1b; font-size: 16px; cursor: pointer; opacity: .5; }
        .ah-err button:hover { opacity: 1; }
        .ah-pager {
          display: flex; align-items: center; justify-content: center;
          gap: 10px; margin-top: 18px;
        }
        .ah-pager button {
          padding: 6px 16px; border: none; border-radius: 8px;
          background: #f1f5f9; font-size: 13px; color: #334155;
          cursor: pointer; transition: background .15s;
        }
        .ah-pager button:hover:not(:disabled) { background: #e2e8f0; }
        .ah-pager button:disabled { opacity: .35; cursor: not-allowed; }
        .ah-pager span { font-size: 13px; color: #94a3b8; }
      `}</style>

      <div className="ah">
        <h1 className="ah-title">{projectName}</h1>

        {error && (
          <div role="alert" className="ah-err">
            <span>{error}</span>
            <button onClick={() => setError('')}>&times;</button>
          </div>
        )}

        <div className="ah-card">
          {loading ? (
            <div className="ah-empty">加载中…</div>
          ) : items.length === 0 ? (
            <div className="ah-empty">暂无标注记录</div>
          ) : (
            items.map(item => {
              const isEditing = editId === item.annotation_id
              return (
                <div key={item.annotation_id}>
                  <div className="ah-row">
                    <div className="ah-content">{item.content}</div>
                    <span className="ah-badge" style={{ background: LABEL_COLORS[item.label] || '#94a3b8' }}>
                      {LABEL_MAP[item.label] || item.label}
                    </span>
                    <span className="ah-date">
                      {item.created_at ? new Date(item.created_at).toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }) : ''}
                    </span>
                    {allowUpdate && (
                      <button className="ah-edit-btn" onClick={() => isEditing ? cancelEdit() : startEdit(item)}>
                        {isEditing ? '取消' : '修改'}
                      </button>
                    )}
                  </div>
                  {isEditing && (
                    <div className="ah-edit-row">
                      <div className="ah-edit-labels">
                        {LABEL_OPTIONS.map(opt => (
                          <button
                            key={opt.value}
                            className={`ah-edit-opt${editLabel === opt.value ? ' sel' : ''}`}
                            style={editLabel === opt.value ? { borderColor: opt.color, color: opt.color, background: opt.color + '10' } : undefined}
                            onClick={() => setEditLabel(opt.value)}
                          >
                            {opt.label}
                          </button>
                        ))}
                      </div>
                      <button className="ah-save" disabled={saving || editLabel === item.label} onClick={saveEdit}>
                        {saving ? '保存中…' : '保存'}
                      </button>
                      <button className="ah-cancel" onClick={cancelEdit}>取消</button>
                    </div>
                  )}
                </div>
              )
            })
          )}
        </div>

        {totalPages > 1 && (
          <div className="ah-pager">
            <button disabled={page <= 1} onClick={() => setPage(page - 1)}>上一页</button>
            <span>{page} / {totalPages}</span>
            <button disabled={page >= totalPages} onClick={() => setPage(page + 1)}>下一页</button>
          </div>
        )}
      </div>
    </>
  )
}
