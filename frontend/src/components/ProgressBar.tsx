interface ProgressBarProps {
  /** 0-1 ratio or 0-100 percentage. Values > 1 are treated as already a percentage. */
  percent: number
  color?: string
  height?: number
  showText?: boolean
}

export default function ProgressBar({ percent, color = '#1890ff', height = 8, showText = true }: ProgressBarProps) {
  const pct = Math.min(100, Math.max(0, percent > 1 ? percent : percent * 100))
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{
        flex: 1,
        height,
        background: '#f0f0f0',
        borderRadius: height / 2,
        overflow: 'hidden',
      }}>
        <div style={{
          width: `${pct}%`,
          height: '100%',
          background: color,
          borderRadius: height / 2,
          transition: 'width 0.3s ease',
        }} />
      </div>
      {showText && <span style={{ fontSize: 13, color: '#666', minWidth: 45 }}>{pct.toFixed(1)}%</span>}
    </div>
  )
}
