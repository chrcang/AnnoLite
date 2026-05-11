import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import Pagination from '../components/Pagination'

describe('Pagination', () => {
  it('renders nothing when totalPages <= 1', () => {
    const { container } = render(<Pagination page={1} totalPages={1} onChange={() => {}} />)
    expect(container.firstChild).toBeNull()
  })

  it('renders page info and buttons', () => {
    render(<Pagination page={2} totalPages={5} onChange={() => {}} />)
    expect(screen.getByText('第 2 / 5 页')).toBeTruthy()
    expect(screen.getByText('上一页')).toBeTruthy()
    expect(screen.getByText('下一页')).toBeTruthy()
  })

  it('disables prev button on first page', () => {
    render(<Pagination page={1} totalPages={5} onChange={() => {}} />)
    expect(screen.getByText('上一页')).toBeDisabled()
    expect(screen.getByText('下一页')).not.toBeDisabled()
  })

  it('disables next button on last page', () => {
    render(<Pagination page={5} totalPages={5} onChange={() => {}} />)
    expect(screen.getByText('上一页')).not.toBeDisabled()
    expect(screen.getByText('下一页')).toBeDisabled()
  })

  it('calls onChange with page-1 on prev click', () => {
    const onChange = vi.fn()
    render(<Pagination page={3} totalPages={5} onChange={onChange} />)
    fireEvent.click(screen.getByText('上一页'))
    expect(onChange).toHaveBeenCalledWith(2)
  })

  it('calls onChange with page+1 on next click', () => {
    const onChange = vi.fn()
    render(<Pagination page={3} totalPages={5} onChange={onChange} />)
    fireEvent.click(screen.getByText('下一页'))
    expect(onChange).toHaveBeenCalledWith(4)
  })
})
