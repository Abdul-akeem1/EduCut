import { plural } from '@/lib/format'
import type { CheckResult, CheckStatus } from '@/types/analysis'

export interface Summary {
  /** The worst status in the report, or null if nothing was checked. */
  status: CheckStatus | null
  title: string
  detail: string
}

/** The overall result shown at the top of the report. */
export function summarise(checks: CheckResult[]): Summary {
  const count = (status: CheckStatus) => checks.filter((check) => check.status === status).length
  const notMet = count('not_met')
  const review = count('needs_review')
  const total = checks.length

  if (total === 0) {
    return { status: null, title: 'Nothing was checked', detail: 'Add a requirement and check the video again.' }
  }
  if (notMet > 0) {
    const andReview = review > 0 ? `, and review ${theItems(review)} marked “Needs review”` : ''
    return {
      status: 'not_met',
      title: `${notMet} of ${plural(total, 'requirement')} not met`,
      detail: `Fix ${theItems(notMet)} marked “Not met” before you submit${andReview}.`,
    }
  }
  if (review > 0) {
    return {
      status: 'needs_review',
      title: `${plural(review, 'item needs', 'items need')} your review`,
      detail: 'Everything else meets the requirements. Check the items marked “Needs review” before you submit.',
    }
  }
  return {
    status: 'met',
    title: 'All requirements met',
    detail: total === 1 ? 'The video meets the requirement you entered.' : `The video meets all ${total} requirements you entered.`,
  }
}

/** "the item" or "the 2 items". */
function theItems(count: number): string {
  return count === 1 ? 'the item' : `the ${count} items`
}
