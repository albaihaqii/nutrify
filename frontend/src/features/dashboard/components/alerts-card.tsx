import { useState } from 'react'
import { id } from '@/locales/id'
import {
  Check,
  CircleCheck,
  Info,
  OctagonAlert,
  TriangleAlert,
  type LucideIcon,
} from 'lucide-react'
import { formatDayTime } from '@/lib/format-time'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState } from '@/components/empty-state'
import { QueryBoundary } from '@/components/query-boundary'
import { type Severity } from '@/components/severity-badge'
import { StatusBadge } from '@/components/status-badge'
import {
  useAcknowledgeAlert,
  useAcknowledgeAlerts,
  useOpenAlerts,
} from '@/features/alerts/api/alerts-queries'
import { type AlertCode, type AlertItem } from '@/features/alerts/data/alerts'
import { alertMessage } from '@/features/alerts/lib/message'

const PAGE_SIZE = 50
/** From this many rows the list is taller than the card, so a scroll hint shows. */
const SCROLL_HINT_ROWS = 4

type Filter = 'all' | Severity

const SEVERITY_ORDER: Severity[] = ['critical', 'warning', 'info']

const SEVERITY_ICON = {
  info: { icon: Info, className: 'bg-status-low-bg text-status-low-fg' },
  warning: {
    icon: TriangleAlert,
    className: 'bg-status-n-bg text-status-n-fg',
  },
  critical: {
    icon: OctagonAlert,
    className: 'bg-status-high-bg text-status-high-fg',
  },
} as const satisfies Record<Severity, { icon: LucideIcon; className: string }>

const KIND = {
  sensor_out_of_range: 'sensor',
  sensor_stale: 'sensor',
  plant_deficiency: 'plant',
  device_offline: 'camera',
} as const satisfies Record<AlertCode, keyof typeof id.alerts.kinds>

function AlertRow({ alert }: { alert: AlertItem }) {
  const acknowledge = useAcknowledgeAlert()
  const { icon: Icon, className } = SEVERITY_ICON[alert.severity]

  return (
    <li className='flex items-center gap-3 py-2.5'>
      <span
        aria-hidden='true'
        className={cn(
          'flex size-8 shrink-0 items-center justify-center rounded-full',
          className
        )}
      >
        <Icon className='size-4' />
      </span>
      <div className='min-w-0 flex-1'>
        <p className='line-clamp-2 text-[13px] leading-[18px] font-medium'>
          <span className='sr-only'>{id.severity[alert.severity]}: </span>
          {alertMessage(alert)}
        </p>
        <p className='mt-0.5 text-xs text-muted-foreground'>
          {formatDayTime(alert.createdAt)} · {id.alerts.kinds[KIND[alert.code]]}
        </p>
      </div>
      {alert.acknowledged ? (
        <span
          role='img'
          aria-label={id.alerts.seen}
          title={id.alerts.seen}
          className='flex size-8 shrink-0 items-center justify-center text-muted-foreground'
        >
          <Check aria-hidden='true' className='size-4' />
        </span>
      ) : (
        <Button
          type='button'
          variant='outline'
          size='icon'
          className='size-8'
          aria-label={id.alerts.acknowledge}
          title={id.alerts.acknowledge}
          disabled={acknowledge.isPending}
          onClick={() => acknowledge.mutate(alert.id)}
        >
          <Check aria-hidden='true' />
        </Button>
      )}
    </li>
  )
}

function FilterChip({
  label,
  count,
  active,
  onClick,
}: {
  label: string
  count: number
  active: boolean
  onClick: () => void
}) {
  return (
    <button
      type='button'
      aria-pressed={active}
      onClick={onClick}
      className={cn(
        'rounded-full border px-3 py-1 text-xs transition-colors focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none',
        active
          ? 'border-primary/30 bg-primary/10 font-semibold text-primary'
          : 'text-muted-foreground hover:bg-accent'
      )}
    >
      {label} {count}
    </button>
  )
}

function AlertsBody({ rows, total }: { rows: AlertItem[]; total: number }) {
  const [filter, setFilter] = useState<Filter>('all')

  const count = (severity: Severity) =>
    rows.filter((row) => row.severity === severity).length
  const chips: Filter[] = [
    'all',
    ...SEVERITY_ORDER.filter(
      (severity) => severity !== 'info' || count(severity) > 0
    ),
  ]
  // The chosen level can vanish when its alerts end: fall back to all of them.
  const active = chips.includes(filter) ? filter : 'all'
  const shown =
    active === 'all' ? rows : rows.filter((row) => row.severity === active)
  const scrolls = shown.length >= SCROLL_HINT_ROWS

  return (
    <>
      <div className='-mt-1 mb-2 flex flex-wrap gap-1.5'>
        {chips.map((chip) => (
          <FilterChip
            key={chip}
            label={
              chip === 'all' ? id.dashboard.alerts.filterAll : id.severity[chip]
            }
            count={chip === 'all' ? rows.length : count(chip)}
            active={chip === active}
            onClick={() => setFilter(chip)}
          />
        ))}
      </div>

      <div className='relative min-h-0 flex-1'>
        <div className='flex max-h-[340px] min-h-0 flex-col overflow-y-auto pr-0.5'>
          {shown.length === 0 ? (
            <p className='py-6 text-center text-sm text-muted-foreground'>
              {id.dashboard.alerts.filterEmpty}
            </p>
          ) : (
            <ul className='flex flex-col divide-y'>
              {shown.map((alert) => (
                <AlertRow key={alert.id} alert={alert} />
              ))}
            </ul>
          )}
          {shown.length > 0 && !scrolls && (
            <div className='mt-2 flex min-h-[70px] flex-1 flex-col items-center justify-center gap-1 rounded-xl border border-dashed p-3 text-center'>
              <CircleCheck aria-hidden='true' className='size-5 text-chart-1' />
              <p className='text-[13px] font-semibold'>
                {id.dashboard.alerts.noOthers}
              </p>
              <p className='text-xs text-muted-foreground'>
                {id.dashboard.alerts.allShown}
              </p>
            </div>
          )}
        </div>
        {scrolls && (
          <div
            aria-hidden='true'
            className='pointer-events-none absolute inset-x-0 bottom-0 h-7 bg-gradient-to-t from-card to-transparent'
          />
        )}
      </div>

      <p className='mt-2.5 border-t pt-3 text-xs text-muted-foreground'>
        {scrolls
          ? `${id.dashboard.alerts.open.replace('{count}', String(total))} · ${id.dashboard.alerts.scrollHint.toLowerCase()}`
          : id.dashboard.alerts.open.replace('{count}', String(total))}
      </p>
    </>
  )
}

function AlertsSkeleton() {
  return (
    <div className='flex flex-col gap-3' aria-hidden='true'>
      <Skeleton className='h-12 w-full' />
      <Skeleton className='h-12 w-full' />
      <Skeleton className='h-12 w-full' />
    </div>
  )
}

/** The alerts that are open now; each one disappears by itself when its condition is over. */
export function AlertsCard() {
  const query = useOpenAlerts(PAGE_SIZE)
  const acknowledgeAll = useAcknowledgeAlerts()
  const unseen = (query.data?.rows ?? [])
    .filter((row) => !row.acknowledged)
    .map((row) => row.id)

  return (
    <Card className='flex flex-col gap-0 p-5 shadow-none'>
      <div className='mb-4 flex items-center justify-between gap-2'>
        <div className='flex items-center gap-2'>
          <h2 className='text-[15px] font-semibold'>
            {id.dashboard.alerts.title}
          </h2>
          {query.data !== undefined && query.data.total > 0 && (
            <StatusBadge tone='high'>
              {id.dashboard.alerts.open.replace(
                '{count}',
                String(query.data.total)
              )}
            </StatusBadge>
          )}
        </div>
        {query.data !== undefined && query.data.total > 0 && (
          <Button
            type='button'
            variant='ghost'
            className='-me-2 h-8 px-2 text-xs font-semibold text-primary'
            disabled={unseen.length === 0 || acknowledgeAll.isPending}
            onClick={() => acknowledgeAll.mutate(unseen)}
          >
            {id.alerts.acknowledgeAll}
          </Button>
        )}
      </div>

      <QueryBoundary
        query={query}
        skeleton={<AlertsSkeleton />}
        empty={{
          when: (data) => data.total === 0,
          view: (
            <EmptyState
              fill
              title={id.dashboard.alerts.empty}
              className='min-h-[200px]'
            />
          ),
        }}
      >
        {(data) => <AlertsBody rows={data.rows} total={data.total} />}
      </QueryBoundary>
    </Card>
  )
}
