import { useEffect, useState, useCallback, useRef } from 'react'
import { useParams, useNavigate, Navigate } from 'react-router-dom'
import * as annotationsApi from '../api/annotations'
import * as projectsApi from '../api/projects'
import type { NextTextResponse } from '../types/annotation'
import AnnotationCard from '../components/AnnotationCard'
import ProgressBar from '../components/ProgressBar'
import { ROUTES } from '../router'

const LABELS: { value: 'positive' | 'negative' | 'neutral'; label: string; color: string; key: string }[] = [
  { value: 'positive', label: '正面', color: '#52c41a', key: '1' },
  { value: 'negative', label: '负面', color: '#ff4d4f', key: '2' },
  { value: 'neutral', label: '中性', color: '#8c8c8c', key: '3' },
]

export default function AnnotationWorkspacePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const projectId = Number(id)

  const [projectName, setProjectName] = useState('')
  const [data, setData] = useState<NextTextResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [startTime, setStartTime] = useState<number>(Date.now())
  const [submitError, setSubmitError] = useState('')
  const [error, setError] = useState('')

  const fetchAbortRef = useRef<AbortController | null>(null)

  const fetchNext = useCallback(async () => {
    if (!id || isNaN(projectId)) return
    fetchAbortRef.current?.abort()
    const controller = new AbortController()
    fetchAbortRef.current = controller
    setLoading(true)
    setSubmitError('')
    setError('')
    try {
      const res = await annotationsApi.getNextText(projectId, controller.signal)
      if (!controller.signal.aborted) {
        setData(res)
        setStartTime(Date.now())
      }
    } catch (err: any) {
      if (err?.name !== 'CanceledError' && !controller.signal.aborted) {
        setError(err.displayMessage || err.message || '获取数据失败')
      }
    }
    if (!controller.signal.aborted) setLoading(false)
  }, [projectId, id])

  useEffect(() => {
    if (!id || isNaN(projectId)) return
    const controller = new AbortController()
    projectsApi.getProject(projectId, controller.signal).then((res) => {
      setProjectName(res.name)
    }).catch((err: any) => {
      if (err?.name !== 'CanceledError') setError(err.displayMessage || err.message || '获取项目信息失败')
    })
    fetchNext()
    return () => {
      controller.abort()
      fetchAbortRef.current?.abort()
    }
  }, [projectId, fetchNext, id])

  if (!id || isNaN(projectId)) return <Navigate to={ROUTES.ANNOTATOR_PROJECTS} replace />

  const handleSubmit = useCallback(async (label: 'positive' | 'negative' | 'neutral') => {
    if (!data?.text_item || submitting) return
    setSubmitting(true)
    setSubmitError('')
    try {
      const elapsed = Date.now() - startTime
      await annotationsApi.submitAnnotation(projectId, {
        text_item_id: data.text_item.id,
        label,
        elapsed_ms: elapsed,
      })
      await fetchNext()
    } catch (err: any) {
      setSubmitError(err.displayMessage || err.message || '提交失败')
    }
    setSubmitting(false)
  }, [data, submitting, startTime, projectId, fetchNext])

  const handleSkip = useCallback(async () => {
    if (!data?.text_item || submitting) return
    setSubmitting(true)
    setSubmitError('')
    try {
      await annotationsApi.skipTextItem(projectId, data.text_item.id)
      await fetchNext()
    } catch (err: any) {
      setSubmitError(err.displayMessage || err.message || '跳过失败')
    }
    setSubmitting(false)
  }, [data, submitting, projectId, fetchNext])

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (submitting || loading) return
      const target = e.target as HTMLElement
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable) return
      if (e.key === '0') {
        handleSkip()
        return
      }
      const label = LABELS.find((l) => l.key === e.key)
      if (label) handleSubmit(label.value)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [submitting, loading, handleSubmit, handleSkip])

  const progress = data?.progress

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <h2 style={{ margin: 0 }}>{projectName || '标注工作台'}</h2>
        <button onClick={() => navigate(ROUTES.ANNOTATOR_PROJECTS)} style={backBtn}>返回任务列表</button>
      </div>

      {progress && (
        <div style={{ marginBottom: 24, background: '#fff', padding: 16, borderRadius: 8, border: '1px solid #e8e8e8' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: 13, color: '#666' }}>
            <span>我的进度: {progress.my_completed} / {progress.project_total}</span>
            <span>{(progress.my_progress * 100).toFixed(1)}%</span>
          </div>
          <ProgressBar percent={progress.my_progress} height={8} showText={false} />
        </div>
      )}

      {loading ? (
        <div role="status" style={{ textAlign: 'center', padding: 80, color: '#999', fontSize: 16 }}>加载中...</div>
      ) : error ? (
        <div role="alert" style={{ textAlign: 'center', padding: 80, background: '#fff2f0', borderRadius: 8, border: '1px solid #ffccc7' }}>
          <h3 style={{ color: '#ff4d4f', marginBottom: 8 }}>{error}</h3>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 12, marginTop: 16 }}>
            <button onClick={() => fetchNext()} style={backBtn}>重试</button>
            <button onClick={() => navigate(ROUTES.ANNOTATOR_PROJECTS)} style={backBtn}>返回任务列表</button>
          </div>
        </div>
      ) : !data?.text_item ? (
        <div role="status" style={{ textAlign: 'center', padding: 80, background: '#f6ffed', borderRadius: 8, border: '1px solid #b7eb8f' }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>&#10003;</div>
          <h3 style={{ color: '#52c41a', marginBottom: 8 }}>所有文本已标注完成！</h3>
          <p style={{ color: '#999' }}>当前项目没有更多待标注文本</p>
          <button onClick={() => navigate(ROUTES.ANNOTATOR_PROJECTS)} style={{ ...backBtn, marginTop: 16 }}>返回任务列表</button>
        </div>
      ) : (
        <>
          <AnnotationCard content={data.text_item.content} externalId={data.text_item.external_id} />

          <div style={{ display: 'flex', justifyContent: 'center', gap: 20, marginTop: 32 }}>
            {LABELS.map((l) => (
              <button
                key={l.value}
                onClick={() => handleSubmit(l.value)}
                disabled={submitting}
                title={`快捷键: ${l.key}`}
                style={{
                  padding: '14px 48px',
                  background: l.color,
                  color: '#fff',
                  border: 'none',
                  borderRadius: 8,
                  fontSize: 18,
                  fontWeight: 600,
                  cursor: submitting ? 'not-allowed' : 'pointer',
                  opacity: submitting ? 0.6 : 1,
                  transition: 'transform 0.1s',
                  minWidth: 120,
                }}
              >
                {l.label} ({l.key})
              </button>
            ))}
            <button
              onClick={handleSkip}
              disabled={submitting}
              title="快捷键: 0"
              style={{
                padding: '14px 48px',
                background: '#d9d9d9',
                color: '#666',
                border: 'none',
                borderRadius: 8,
                fontSize: 18,
                fontWeight: 600,
                cursor: submitting ? 'not-allowed' : 'pointer',
                opacity: submitting ? 0.6 : 1,
                transition: 'transform 0.1s',
                minWidth: 120,
              }}
            >
              跳过 (0)
            </button>
          </div>
          <p style={{ textAlign: 'center', marginTop: 12, fontSize: 12, color: '#999' }}>
            提示: 可使用键盘 1/2/3 快速选择标签，0 跳过
          </p>

          {submitting && (
            <div style={{ textAlign: 'center', marginTop: 16, color: '#1890ff', fontSize: 14 }}>提交中...</div>
          )}
        </>
      )}

      {!error && submitError && (
        <div role="alert" style={{ marginTop: 16, padding: '8px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', textAlign: 'center', fontSize: 13 }}>
          {submitError}
        </div>
      )}
    </div>
  )
}

const backBtn: React.CSSProperties = {
  padding: '6px 16px',
  background: '#fff',
  border: '1px solid #d9d9d9',
  borderRadius: 6,
  cursor: 'pointer',
  fontSize: 13,
}
