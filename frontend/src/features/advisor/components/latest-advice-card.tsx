import { type ReactNode } from 'react'
import { Sparkles } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState } from '@/components/empty-state'
import { QueryBoundary } from '@/components/query-boundary'
import { useLatestAdvice } from '../api/advice-queries'
import { AdviceBody } from './advice-body'

interface LatestAdviceCardProps {
  title: string
  emptyTitle: string
  emptyDescription?: string
  /** Fixed-height layout for the Dashboard, where the text is clamped. */
  compact?: boolean
  /** Extra controls at the right of the title, such as a link. */
  action?: ReactNode
}

function AdviceSkeleton() {
  return (
    <div className='flex flex-col gap-2.5' aria-hidden='true'>
      <Skeleton className='h-4 w-2/5' />
      <Skeleton className='h-5 w-4/5' />
      <Skeleton className='h-10 w-full' />
      <Skeleton className='h-16 w-full' />
    </div>
  )
}

function CompactEmpty({
  title,
  description,
}: {
  title: string
  description?: string
}) {
  return (
    <div className='flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 rounded-xl border border-dashed p-5 text-center'>
      <span className='inline-flex size-11 items-center justify-center rounded-full bg-primary/10 text-primary'>
        <Sparkles aria-hidden='true' className='size-[22px]' />
      </span>
      <p className='font-semibold'>{title}</p>
      {description && (
        <p className='max-w-[260px] text-muted-foreground'>{description}</p>
      )}
    </div>
  )
}

/** The newest advice, for the Dashboard and the Live page. */
export function LatestAdviceCard({
  title,
  emptyTitle,
  emptyDescription,
  compact = false,
  action,
}: LatestAdviceCardProps) {
  const query = useLatestAdvice()

  return (
    <Card className='gap-0 p-5 shadow-none'>
      <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
        <h2 className='text-[15px] font-semibold'>{title}</h2>
        {action}
      </div>

      <QueryBoundary
        query={query}
        skeleton={<AdviceSkeleton />}
        empty={{
          when: (advice) => advice === null,
          view: compact ? (
            <CompactEmpty title={emptyTitle} description={emptyDescription} />
          ) : (
            <EmptyState
              fill
              title={emptyTitle}
              description={emptyDescription}
              className='min-h-[200px]'
            />
          ),
        }}
      >
        {(advice) => advice && <AdviceBody advice={advice} compact={compact} />}
      </QueryBoundary>
    </Card>
  )
}
