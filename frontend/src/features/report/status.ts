import { CircleCheck, CircleX, TriangleAlert, type LucideIcon } from 'lucide-react'
import type { CheckStatus } from '@/types/analysis'

interface StatusStyle {
  label: string
  Icon: LucideIcon
  badge: string
  border: string
}

// Every status has its own icon and word, so colour is never the only signal
export const STATUS_STYLES: Record<CheckStatus, StatusStyle> = {
  met: {
    label: 'Met',
    Icon: CircleCheck,
    badge: 'bg-emerald-50 text-emerald-800 ring-emerald-600/30',
    border: 'border-l-emerald-600',
  },
  not_met: {
    label: 'Not met',
    Icon: CircleX,
    badge: 'bg-red-50 text-red-800 ring-red-600/30',
    border: 'border-l-red-600',
  },
  needs_review: {
    label: 'Needs review',
    Icon: TriangleAlert,
    badge: 'bg-amber-50 text-amber-900 ring-amber-600/40',
    border: 'border-l-amber-500',
  },
}
