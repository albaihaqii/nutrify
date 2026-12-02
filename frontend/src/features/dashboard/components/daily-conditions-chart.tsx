import { id } from '@/locales/id'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { type PlantStatus } from '@/lib/plant-status'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState } from '@/components/empty-state'
import { QueryBoundary } from '@/components/query-boundary'
import { useDailyConditions } from '../api/dashboard-queries'
import { type DailyCondition } from '../data/daily-conditions'

// Bottom to top: this is also the stacking order.
const STATUSES: PlantStatus[] = ['ok', 'n', 'fe', 'check']

const COLORS: Record<PlantStatus, string> = {
  ok: 'var(--chart-1)',
  n: 'var(--chart-3)',
  fe: 'var(--chart-4)',
  check: 'var(--chart-5)',
}

const AXIS_TICK = { fontSize: 11, fill: 'var(--muted-foreground)' }
const Y_TICKS = [0, 2, 4, 6]

function DailyTooltip({
  active,
  payload,
}: {
  active?: boolean
  payload?: ReadonlyArray<{ payload?: DailyCondition }>
}) {
  const day = payload?.[0]?.payload
  if (!active || !day) return null

  return (
    <div className='rounded-lg border bg-card px-3 py-2 text-xs shadow-md'>
      <div className='mb-1 font-semibold'>{day.label}</div>
      {STATUSES.map((status) => (
        <div key={status} className='flex items-center gap-2'>
          <span
            aria-hidden='true'
            className='size-2.5 rounded-[3px]'
            style={{ background: COLORS[status] }}
          />
          {id.plantStatus[status]}
          <span className='ms-auto font-medium tabular-nums'>
            {day[status]}
          </span>
        </div>
      ))}
    </div>
  )
}

function DailyBody({ days }: { days: DailyCondition[] }) {
  const today = days[days.length - 1]

  return (
    <>
      <div
        role='img'
        aria-label={id.dashboard.daily.ariaLabel}
        className='mt-3.5 min-h-0 flex-1'
      >
        <ResponsiveContainer width='100%' height='100%'>
          <BarChart
            data={days}
            margin={{ top: 8, right: 4, bottom: 0, left: 0 }}
          >
            <CartesianGrid
              vertical={false}
              strokeDasharray='3 3'
              stroke='var(--border)'
            />
            <XAxis
              dataKey='label'
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={false}
              tickMargin={8}
            />
            <YAxis
              domain={[0, 6]}
              ticks={Y_TICKS}
              width={24}
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              cursor={{ fill: 'var(--muted)', opacity: 0.5 }}
              content={<DailyTooltip />}
            />
            {STATUSES.map((status) => (
              <Bar
                key={status}
                dataKey={status}
                stackId='plants'
                fill={COLORS[status]}
                stroke='var(--card)'
                strokeWidth={1.5}
                radius={2}
                maxBarSize={38}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      {today && (
        <div className='mt-3.5 border-t pt-3.5'>
          <p className='mb-1.5 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase'>
            {id.dashboard.daily.today}
          </p>
          <ul className='grid grid-cols-2 gap-2'>
            {STATUSES.map((status) => (
              <li
                key={status}
                className='flex items-center gap-2 rounded-lg bg-muted/60 px-2.5 py-1.5 text-[12.5px]'
              >
                <span
                  aria-hidden='true'
                  className='size-2.5 flex-none rounded-[3px]'
                  style={{ background: COLORS[status] }}
                />
                <span className='min-w-0 flex-1 whitespace-nowrap'>
                  {id.plantStatus[status]}
                </span>
                <span className='font-bold tabular-nums'>{today[status]}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  )
}

export function DailyConditionsChart() {
  const query = useDailyConditions()

  return (
    <Card className='flex flex-col gap-0 p-5 shadow-none'>
      <div>
        <h2 className='text-[15px] font-semibold'>
          {id.dashboard.daily.title}
        </h2>
        <p className='text-[12.5px] text-muted-foreground'>
          {id.dashboard.daily.subtitle}
        </p>
      </div>

      <QueryBoundary
        query={query}
        skeleton={<Skeleton className='mt-3.5 min-h-0 w-full flex-1' />}
        empty={{
          when: (days) => days.length === 0,
          view: (
            <EmptyState
              fill
              title={id.dashboard.daily.empty}
              className='mt-3.5 min-h-0'
            />
          ),
        }}
      >
        {(days) => <DailyBody days={days} />}
      </QueryBoundary>
    </Card>
  )
}
