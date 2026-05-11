import { useEffect, useState } from 'react'
import { useParams, useNavigate, Navigate } from 'react-router-dom'
import * as projectsApi from '../api/projects'
import * as usersApi from '../api/users'
import type { Project, ProjectCreateParams } from '../types/project'
import type { UserItem } from '../types/user'
import { ROUTES } from '../router'

export default function AdminProjectDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isNew = !id

  const [form, setForm] = useState<ProjectCreateParams>({
    name: '',
    description: '',
    required_annotations_per_item: 1,
    allow_update_annotation: true,
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [exporting, setExporting] = useState(false)
  const [annotators, setAnnotators] = useState<UserItem[]>([])
  const [assignedIds, setAssignedIds] = useState<number[]>([])
  const [assignmentSaving, setAssignmentSaving] = useState(false)

  useEffect(() => {
    if (!id || isNaN(Number(id))) return
    const controller = new AbortController()
    Promise.all([
      projectsApi.getProject(Number(id), controller.signal),
      usersApi.getUsers({ role: 'annotator', page_size: 100 }, controller.signal),
      projectsApi.getProjectAssignments(Number(id), controller.signal),
    ]).then(([res, users, assignments]) => {
      const d = res
      setForm({
        name: d.name,
        description: d.description || '',
        required_annotations_per_item: d.required_annotations_per_item,
        allow_update_annotation: d.allow_update_annotation,
      })
      setAnnotators(users.items || [])
      setAssignedIds((assignments.annotators || []).map((user) => user.id))
    }).catch((err: any) => {
      if (err?.name !== 'CanceledError') setError(err?.displayMessage || err?.message || '加载项目失败')
    })
    return () => controller.abort()
  }, [id])

  const toggleAssignment = (annotatorId: number) => {
    setAssignedIds((current) => (
      current.includes(annotatorId)
        ? current.filter((itemId) => itemId !== annotatorId)
        : [...current, annotatorId]
    ))
  }

  if (id && isNaN(Number(id))) return <Navigate to={ROUTES.ADMIN_PROJECTS} replace />

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.name.trim()) { setError('请输入项目名称'); return }
    const clamped = Math.min(10, Math.max(1, Math.round(form.required_annotations_per_item ?? 1)))
    setLoading(true)
    setError('')
    try {
      const payload = { ...form, required_annotations_per_item: clamped }
      if (id) {
        await projectsApi.updateProject(Number(id), payload)
        await projectsApi.updateProjectAssignments(Number(id), assignedIds)
      } else {
        await projectsApi.createProject(payload)
      }
      navigate(ROUTES.ADMIN_PROJECTS)
    } catch (err: any) {
      setError(err.displayMessage || err.message || '保存失败')
    }
    setLoading(false)
  }

  const handleExport = async () => {
    if (!id) return
    setExporting(true)
    try {
      const blob = await projectsApi.exportAnnotations(Number(id))
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `annotations_project_${id}.csv`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err: any) {
      setError(err.displayMessage || err.message || '导出失败')
    }
    setExporting(false)
  }

  const handleSaveAssignments = async () => {
    if (!id) return
    setAssignmentSaving(true)
    setError('')
    try {
      const result = await projectsApi.updateProjectAssignments(Number(id), assignedIds)
      setAssignedIds((result.annotators || []).map((user) => user.id))
    } catch (err: any) {
      setError(err.displayMessage || err.message || '保存分配失败')
    }
    setAssignmentSaving(false)
  }

  return (
    <div style={{ maxWidth: 600 }}>
      <h2 style={{ marginBottom: 24 }}>{isNew ? '创建项目' : '编辑项目'}</h2>
      <form onSubmit={handleSubmit}>
        <div style={fieldStyle}>
          <label style={labelStyle}>项目名称 *</label>
          <input
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="请输入项目名称"
            style={inputStyle}
            maxLength={128}
          />
        </div>
        <div style={fieldStyle}>
          <label style={labelStyle}>项目描述</label>
          <textarea
            value={form.description || ''}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="请输入项目描述"
            style={{ ...inputStyle, minHeight: 80, resize: 'vertical' }}
            maxLength={2000}
          />
        </div>
        <div style={fieldStyle}>
          <label style={labelStyle}>每条文本需要标注次数</label>
          <input
            type="number"
            value={form.required_annotations_per_item}
            onChange={(e) => setForm({ ...form, required_annotations_per_item: Number(e.target.value) })}
            min={1}
            max={10}
            style={inputStyle}
          />
        </div>
        <div style={fieldStyle}>
          <label style={{ ...labelStyle, display: 'flex', alignItems: 'center', gap: 8 }}>
            <input
              type="checkbox"
              checked={form.allow_update_annotation}
              onChange={(e) => setForm({ ...form, allow_update_annotation: e.target.checked })}
            />
            允许标注员修改标注结果
          </label>
        </div>
        {!isNew && (
          <div style={fieldStyle}>
            <label style={labelStyle}>项目标注员</label>
            <div style={assignmentBoxStyle}>
              {annotators.length === 0 ? (
                <div style={assignmentEmptyStyle}>暂无标注员</div>
              ) : annotators.map((user) => (
                <label key={user.id} style={assignmentItemStyle}>
                  <input
                    type="checkbox"
                    checked={assignedIds.includes(user.id)}
                    onChange={() => toggleAssignment(user.id)}
                  />
                  <span>{user.display_name || user.username}</span>
                  <span style={assignmentUsernameStyle}>{user.username}</span>
                </label>
              ))}
            </div>
            <button type="button" disabled={assignmentSaving} onClick={handleSaveAssignments} style={{ ...cancelBtn, marginTop: 8 }}>
              {assignmentSaving ? '保存中...' : '保存分配'}
            </button>
          </div>
        )}
        {error && <div role="alert" style={{ marginBottom: 16, color: '#ff4d4f', fontSize: 13 }}>{error}</div>}
        <div style={{ display: 'flex', gap: 12 }}>
          <button type="submit" disabled={loading} style={primaryBtn}>
            {loading ? '保存中...' : '保存'}
          </button>
          <button type="button" onClick={() => navigate(ROUTES.ADMIN_PROJECTS)} style={cancelBtn}>取消</button>
          {!isNew && (
            <button type="button" disabled={exporting} onClick={handleExport} style={cancelBtn}>
              {exporting ? '导出中...' : '导出标注'}
            </button>
          )}
        </div>
      </form>
    </div>
  )
}

const fieldStyle: React.CSSProperties = { marginBottom: 20 }
const labelStyle: React.CSSProperties = { display: 'block', marginBottom: 6, fontSize: 14, color: '#555' }
const inputStyle: React.CSSProperties = {
  width: '100%',
  padding: '8px 12px',
  border: '1px solid #d9d9d9',
  borderRadius: 6,
  fontSize: 14,
  outline: 'none',
  boxSizing: 'border-box',
}
const assignmentBoxStyle: React.CSSProperties = {
  border: '1px solid #d9d9d9',
  borderRadius: 6,
  padding: 8,
  maxHeight: 220,
  overflowY: 'auto',
}
const assignmentItemStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: 8,
  padding: '6px 4px',
  fontSize: 14,
}
const assignmentUsernameStyle: React.CSSProperties = {
  marginLeft: 'auto',
  color: '#999',
  fontSize: 12,
}
const assignmentEmptyStyle: React.CSSProperties = {
  color: '#999',
  fontSize: 13,
  padding: 8,
}
const primaryBtn: React.CSSProperties = {
  padding: '8px 24px',
  background: '#1890ff',
  color: '#fff',
  border: 'none',
  borderRadius: 6,
  cursor: 'pointer',
  fontSize: 14,
}
const cancelBtn: React.CSSProperties = {
  padding: '8px 24px',
  background: '#fff',
  color: '#666',
  border: '1px solid #d9d9d9',
  borderRadius: 6,
  cursor: 'pointer',
  fontSize: 14,
}
