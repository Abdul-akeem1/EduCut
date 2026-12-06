import { useId } from 'react'
import { Button } from '@/components/ui/button'
import { formatDuration } from '@/lib/format'
import type { CheckResult } from '@/types/analysis'
import { STATUS_STYLES } from './status'
import { StatusBadge } from './StatusBadge'

interface Props {
  check: CheckResult
  /** Moves the video to a time. Without it, no "Go to" button is shown. */
  onJump?: (seconds: number) => void
}

/** One requirement and how the video measured up against it. */
export function CheckCard({ check, onJump }: Props) {
  const headingId = useId()
  const { at } = check

  return (
    <article
      aria-labelledby={headingId}
      className={`space-y-2 rounded-lg border border-l-4 p-4 break-inside-avoid ${STATUS_STYLES[check.status].border}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 id={headingId} className="font-semibold">
          {check.requirement}
        </h3>
        <StatusBadge status={check.status} />
      </div>
      <p className="text-sm">{check.measured}</p>
      <p className="text-sm text-muted-foreground">{check.message}</p>
      {at !== undefined && onJump && (
        <Button variant="outline" size="sm" className="print:hidden" onClick={() => onJump(at)}>
          Go to {formatDuration(at)} in the video
        </Button>
      )}
    </article>
  )
}
