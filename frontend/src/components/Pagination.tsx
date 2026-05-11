interface PaginationProps {
  page: number
  totalPages: number
  onChange: (page: number) => void
}

export default function Pagination({ page, totalPages, onChange }: PaginationProps) {
  if (totalPages <= 1) return null
  return (
    <nav aria-label="分页导航" style={{ display: 'flex', justifyContent: 'center', gap: 8, marginTop: 16 }}>
      <button
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
        style={btnStyle}
        aria-label="上一页"
      >
        上一页
      </button>
      <span style={{ lineHeight: '32px', fontSize: 14, color: '#666' }} aria-live="polite" aria-atomic="true">
        第 {page} / {totalPages} 页
      </span>
      <button
        disabled={page >= totalPages}
        onClick={() => onChange(page + 1)}
        style={btnStyle}
        aria-label="下一页"
      >
        下一页
      </button>
    </nav>
  )
}

const btnStyle: React.CSSProperties = {
  padding: '4px 16px',
  border: '1px solid #d9d9d9',
  borderRadius: 4,
  background: '#fff',
  cursor: 'pointer',
  fontSize: 14,
}
