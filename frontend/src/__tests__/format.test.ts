import { describe, it, expect } from 'vitest'
import { formatDate, formatPercent, formatDuration, STATUS_MAP, STATUS_COLORS } from '../utils/format'

describe('formatDate', () => {
  it('returns empty string for falsy input', () => {
    expect(formatDate('')).toBe('')
  })

  it('returns original string for invalid date', () => {
    expect(formatDate('not-a-date')).toBe('not-a-date')
  })

  it('formats valid ISO date string', () => {
    const result = formatDate('2024-01-15T10:30:00Z')
    expect(result).toBeTruthy()
    expect(result).not.toBe('2024-01-15T10:30:00Z')
  })
})

describe('formatPercent', () => {
  it('formats 0 as 0.0%', () => {
    expect(formatPercent(0)).toBe('0.0%')
  })

  it('formats 1 as 100.0%', () => {
    expect(formatPercent(1)).toBe('100.0%')
  })

  it('formats 0.5 as 50.0%', () => {
    expect(formatPercent(0.5)).toBe('50.0%')
  })

  it('respects custom decimals', () => {
    expect(formatPercent(0.12345, 2)).toBe('12.35%')
    expect(formatPercent(0.5, 0)).toBe('50%')
  })

  it('handles values > 1 as already percentages', () => {
    expect(formatPercent(50)).toBe('50.0%')
    expect(formatPercent(100)).toBe('100.0%')
  })
})

describe('formatDuration', () => {
  it('formats milliseconds under 1s', () => {
    expect(formatDuration(500)).toBe('500ms')
  })

  it('formats seconds', () => {
    expect(formatDuration(1500)).toBe('1.5s')
    expect(formatDuration(30000)).toBe('30.0s')
  })

  it('formats minutes and seconds', () => {
    expect(formatDuration(61000)).toBe('1m1s')
    expect(formatDuration(125000)).toBe('2m5s')
  })

  it('handles zero', () => {
    expect(formatDuration(0)).toBe('0ms')
  })
})

describe('STATUS_MAP', () => {
  it('maps all known statuses', () => {
    expect(STATUS_MAP.draft).toBe('草稿')
    expect(STATUS_MAP.active).toBe('进行中')
    expect(STATUS_MAP.paused).toBe('已暂停')
    expect(STATUS_MAP.completed).toBe('已完成')
    expect(STATUS_MAP.archived).toBe('已归档')
  })
})

describe('STATUS_COLORS', () => {
  it('has color for each status', () => {
    expect(STATUS_COLORS.draft).toBe('default')
    expect(STATUS_COLORS.active).toBe('processing')
    expect(STATUS_COLORS.paused).toBe('warning')
    expect(STATUS_COLORS.completed).toBe('success')
  })
})
