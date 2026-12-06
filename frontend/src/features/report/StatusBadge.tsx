import type { CheckStatus } from '@/types/analysis'
import { STATUS_STYLES } from './status'

export function StatusBadge({ status }: { status: CheckStatus }) {
  const { label, Icon, badge } = STATUS_STYLES[status]
  return (
    <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-sm font-medium ring-1 ${badge}`}>
      <Icon aria-hidden className="size-4" />
      <span className="sr-only">Status: </span>
      {label}
    </span>
  )
}
