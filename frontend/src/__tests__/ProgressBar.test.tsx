import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import ProgressBar from '../components/ProgressBar'

describe('ProgressBar', () => {
  it('shows percentage text by default', () => {
    render(<ProgressBar percent={0.5} />)
    expect(screen.getByText('50.0%')).toBeTruthy()
  })

  it('hides text when showText is false', () => {
    const { container } = render(<ProgressBar percent={0.5} showText={false} />)
    expect(container.querySelector('span')).toBeNull()
  })

  it('clamps percent to 0-100 range', () => {
    render(<ProgressBar percent={150} />)
    expect(screen.getByText('100.0%')).toBeTruthy()
  })

  it('treats value > 1 as already a percentage', () => {
    render(<ProgressBar percent={1.5} />)
    expect(screen.getByText('1.5%')).toBeTruthy()
  })

  it('converts 0-1 ratio to percentage', () => {
    render(<ProgressBar percent={1} />)
    expect(screen.getByText('100.0%')).toBeTruthy()
  })

  it('clamps negative percent to 0', () => {
    render(<ProgressBar percent={-0.5} />)
    expect(screen.getByText('0.0%')).toBeTruthy()
  })

  it('renders zero percent', () => {
    render(<ProgressBar percent={0} />)
    expect(screen.getByText('0.0%')).toBeTruthy()
  })
})
