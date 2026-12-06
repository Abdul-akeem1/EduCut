import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { CheckResult } from '@/types/analysis'
import { CheckCard } from './CheckCard'

const MET: CheckResult = {
  id: 'length',
  requirement: 'Maximum length 5:00',
  status: 'met',
  measured: '4:12 of 5:00 maximum (0:48 under)',
  message: 'The video length meets the requirement.',
}

const OVER: CheckResult = {
  ...MET,
  status: 'not_met',
  measured: '5:30 of 5:00 maximum (0:30 over)',
  message: 'The video is 0:30 longer than the 5:00 maximum.',
  at: 300,
}

describe('CheckCard', () => {
  it('shows the requirement, what was measured and the message', () => {
    render(<CheckCard check={MET} />)

    const card = screen.getByRole('article', { name: 'Maximum length 5:00' })
    expect(within(card).getByRole('heading', { name: 'Maximum length 5:00' })).toBeInTheDocument()
    expect(card).toHaveTextContent('4:12 of 5:00 maximum (0:48 under)')
    expect(card).toHaveTextContent('The video length meets the requirement.')
  })

  it.each([
    ['met', 'Met'],
    ['not_met', 'Not met'],
    ['needs_review', 'Needs review'],
  ] as const)('names the %s status in words, not only by colour', (status, label) => {
    render(<CheckCard check={{ ...MET, status }} />)

    const badge = screen.getByText(label, { exact: false })
    expect(badge).toHaveTextContent(`Status: ${label}`)
    // The icon is decoration, so screen readers skip it
    expect(badge.querySelector('svg')).toHaveAttribute('aria-hidden', 'true')
  })

  it('offers to go to the time where the problem starts', () => {
    const onJump = vi.fn()
    render(<CheckCard check={OVER} onJump={onJump} />)

    fireEvent.click(screen.getByRole('button', { name: 'Go to 5:00 in the video' }))

    expect(onJump).toHaveBeenCalledWith(300)
  })

  it('has no "Go to" button without a time', () => {
    render(<CheckCard check={MET} onJump={vi.fn()} />)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })

  it('has no "Go to" button without a video to move', () => {
    render(<CheckCard check={OVER} />)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })
})
