export function formatDate(dateStr: string): string {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return dateStr
  return d.toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

export function formatPercent(value: number, decimals: number = 1): string {
  if (!isFinite(value)) return '0%'
  // Contract: API returns ratios in [0, 1] range (e.g. 0.75 = 75%).
  // Values > 1 are treated as already-percentage values (e.g. 75.0 = 75%).
  const pct = value > 1 ? value : value * 100
  return pct.toFixed(decimals) + '%'
}

export function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`
  const m = Math.floor(ms / 60000)
  const s = Math.floor((ms % 60000) / 1000)
  return `${m}m${s}s`
}

export const STATUS_MAP: Record<string, string> = {
  draft: '草稿',
  active: '进行中',
  paused: '已暂停',
  completed: '已完成',
  archived: '已归档',
}

export const STATUS_COLORS: Record<string, string> = {
  draft: 'default',
  active: 'processing',
  paused: 'warning',
  completed: 'success',
  archived: 'default',
}
