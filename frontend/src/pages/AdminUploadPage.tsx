import { useState } from 'react'
import { useParams, Navigate } from 'react-router-dom'
import * as projectsApi from '../api/projects'
import UploadBox from '../components/UploadBox'
import { ROUTES } from '../router'

export default function AdminUploadPage() {
  const { id } = useParams()
  const projectId = Number(id)

  const [file, setFile] = useState<File | null>(null)
  const [hasHeader, setHasHeader] = useState(true)
  const [contentColumn, setContentColumn] = useState('content')
  const [externalIdColumn, setExternalIdColumn] = useState('external_id')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState('')

  if (!id || isNaN(projectId)) return <Navigate to={ROUTES.ADMIN_PROJECTS} replace />

  const handleUpload = async () => {
    if (!file) { setError('请选择文件'); return }
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const res = await projectsApi.uploadTextItems(projectId, file, {
        has_header: hasHeader,
        content_column: contentColumn,
        external_id_column: externalIdColumn,
      })
      setResult(res)
      setFile(null)
    } catch (err: any) {
      setError(err.displayMessage || err.message || '上传失败')
    }
    setLoading(false)
  }

  return (
    <div style={{ maxWidth: 700 }}>
      <h2 style={{ marginBottom: 24 }}>上传待标注文本</h2>

      <UploadBox onFileSelect={setFile} />

      {file && file.name.endsWith('.csv') && (
        <div style={{ marginTop: 20, background: '#fff', padding: 20, borderRadius: 8, border: '1px solid #e8e8e8' }}>
          <h4 style={{ margin: '0 0 12px', color: '#555' }}>CSV 配置</h4>
          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'center' }}>
            <label style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 4 }}>
              <input type="checkbox" checked={hasHeader} onChange={(e) => setHasHeader(e.target.checked)} />
              包含表头
            </label>
            <div>
              <label style={{ fontSize: 12, color: '#999' }}>内容列名</label>
              <input value={contentColumn} onChange={(e) => setContentColumn(e.target.value)} style={miniInput} />
            </div>
            <div>
              <label style={{ fontSize: 12, color: '#999' }}>ID 列名</label>
              <input value={externalIdColumn} onChange={(e) => setExternalIdColumn(e.target.value)} style={miniInput} />
            </div>
          </div>
        </div>
      )}

      <div style={{ marginTop: 16 }}>
        <p style={{ fontSize: 13, color: '#999', margin: '0 0 12px' }}>
          格式说明：CSV 文件需包含 content 列（可配置），TXT 文件每行一条文本。单条文本最长 2000 字符，文件大小限制 10MB。
        </p>
        <button onClick={handleUpload} disabled={loading || !file} style={primaryBtn}>
          {loading ? '上传中...' : '开始上传'}
        </button>
      </div>

      {error && (
        <div role="alert" style={{ marginTop: 16, padding: '10px 16px', background: '#fff2f0', border: '1px solid #ffccc7', borderRadius: 6, color: '#ff4d4f', fontSize: 13 }}>
          {error}
        </div>
      )}

      {result && (
        <div role="status" style={{ marginTop: 16, padding: 20, background: '#f6ffed', border: '1px solid #b7eb8f', borderRadius: 8 }}>
          <h4 style={{ margin: '0 0 12px', color: '#52c41a' }}>上传结果</h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12, fontSize: 14 }}>
            <div>总行数: <strong>{result.total_rows}</strong></div>
            <div>成功导入: <strong style={{ color: '#52c41a' }}>{result.inserted_count}</strong></div>
            <div>重复跳过: <strong style={{ color: '#faad14' }}>{result.duplicate_count}</strong></div>
            <div>无效行: <strong style={{ color: '#ff4d4f' }}>{result.invalid_count}</strong></div>
          </div>
          {result.errors?.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <p style={{ fontSize: 13, color: '#999', marginBottom: 4 }}>错误详情：</p>
              {result.errors.slice(0, 10).map((err: any, i: number) => (
                <div key={i} style={{ fontSize: 12, color: '#ff4d4f' }}>第 {err.row} 行: {err.reason}</div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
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

const miniInput: React.CSSProperties = {
  padding: '4px 8px',
  border: '1px solid #d9d9d9',
  borderRadius: 4,
  fontSize: 13,
  width: 100,
  marginLeft: 4,
}
