import { Link } from '@tanstack/react-router'
import { id } from '@/locales/id'
import { Button } from '@/components/ui/button'
import { LatestAdviceCard } from '@/features/advisor/components/latest-advice-card'

export function AdvisorCard() {
  return (
    <LatestAdviceCard
      title={id.dashboard.advisor.title}
      emptyTitle={id.dashboard.advisor.empty}
      emptyDescription={id.dashboard.advisor.emptyHint}
      compact
      action={
        <Button
          asChild
          variant='ghost'
          className='-me-2 h-8 px-2 text-xs font-semibold text-primary'
        >
          <Link to='/advisor'>{id.dashboard.advisor.viewAll}</Link>
        </Button>
      }
    />
  )
}
