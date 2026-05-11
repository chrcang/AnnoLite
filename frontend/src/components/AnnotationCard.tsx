interface AnnotationCardProps {
  content: string
  externalId?: string | null
}

export default function AnnotationCard({ content, externalId }: AnnotationCardProps) {
  return (
    <div style={{
      background: '#fff',
      border: '1px solid #e8e8e8',
      borderRadius: 8,
      padding: 32,
      minHeight: 120,
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
    }}>
      {externalId && (
        <div style={{ fontSize: 12, color: '#999', marginBottom: 8 }}>ID: {externalId}</div>
      )}
      <p style={{ fontSize: 20, lineHeight: 1.8, margin: 0, color: '#333' }}>{content}</p>
    </div>
  )
}
