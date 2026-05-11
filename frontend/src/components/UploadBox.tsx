import { useRef, useState, useCallback } from 'react'

const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10MB

interface UploadBoxProps {
  onFileSelect: (file: File) => void
  accept?: string
}

export default function UploadBox({ onFileSelect, accept = '.csv,.txt' }: UploadBoxProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragOver, setDragOver] = useState(false)
  const [fileName, setFileName] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleFile = useCallback((file: File) => {
    if (file.size > MAX_FILE_SIZE) {
      setError(`文件大小超过 10MB 限制 (${(file.size / 1024 / 1024).toFixed(1)}MB)`)
      return
    }
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (ext && !['csv', 'txt'].includes(ext)) {
      setError(`不支持的文件格式: .${ext}，请上传 CSV 或 TXT 文件`)
      return
    }
    setError(null)
    setFileName(file.name)
    onFileSelect(file)
  }, [onFileSelect])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const files = e.dataTransfer.files
    if (files.length === 0) return
    if (files.length > 1) {
      setError('仅支持上传单个文件，已选取第一个文件')
    }
    handleFile(files[0])
  }, [handleFile])

  const handleKeyDown = useCallback((e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') {
      e.preventDefault()
      inputRef.current?.click()
    }
  }, [])

  return (
    <div
      role="button"
      tabIndex={0}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      onKeyDown={handleKeyDown}
      style={{
        border: `2px dashed ${dragOver ? '#1890ff' : '#d9d9d9'}`,
        borderRadius: 8,
        padding: 48,
        textAlign: 'center',
        cursor: 'pointer',
        background: dragOver ? '#e6f7ff' : '#fafafa',
        outlineOffset: 4,
        transition: 'all 0.2s',
      }}
    >
      <input ref={inputRef} type="file" accept={accept} hidden onChange={(e) => {
        const file = e.target.files?.[0]
        if (file) handleFile(file)
        e.target.value = ''
      }} />
      <div style={{ fontSize: 40, color: '#1890ff', marginBottom: 12 }}>&#8682;</div>
      {fileName ? (
        <p style={{ fontSize: 16, color: '#333' }}>已选择: {fileName}</p>
      ) : (
        <>
          <p style={{ fontSize: 16, color: '#333', margin: '0 0 8px' }}>点击或拖拽文件到此处上传</p>
          <p style={{ fontSize: 13, color: '#999', margin: 0 }}>支持 CSV 和 TXT 格式，最大 10MB</p>
        </>
      )}
      {error && (
        <p role="alert" style={{ fontSize: 13, color: '#ff4d4f', margin: '8px 0 0' }}>{error}</p>
      )}
    </div>
  )
}
