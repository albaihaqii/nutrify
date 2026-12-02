import { id } from '@/locales/id'
import { formatDayTime } from '@/lib/format-time'
import { SeverityBadge } from '@/components/severity-badge'
import { type AdviceItem } from '../data/advice'
import { targetLabel } from '../lib/target'
import { AdviceSourceBadge } from './source-badge'
import { TextList } from './text-list'

interface AdviceBodyProps {
  advice: AdviceItem
  /** Dashboard view: clamped lines, a fade at the bottom and a pinned note. */
  compact?: boolean
}

function AdviceHeader({ advice }: { advice: AdviceItem }) {
  return (
    <div className='mb-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground'>
      <SeverityBadge severity={advice.severity} />
      <AdviceSourceBadge source={advice.source} />
      <span>
        {id.advisor.latest.about
          .replace('{target}', targetLabel(advice.plantPosition))
          .replace('{time}', formatDayTime(advice.createdAt))}
      </span>
    </div>
  )
}

const SECTION_LABEL =
  'mb-1.5 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase'

function CompactAdviceBody({ advice }: { advice: AdviceItem }) {
  return (
    <>
      <div className='relative min-h-0 flex-1 overflow-hidden'>
        <AdviceHeader advice={advice} />
        <p className='mt-3 line-clamp-2 text-[15px] leading-[22px] font-semibold'>
          {advice.summary}
        </p>
        {advice.likelyCauses.length > 0 && (
          <div className='mt-3.5'>
            <p className={SECTION_LABEL}>{id.advisor.latest.causeLabel}</p>
            <ul className='flex flex-col gap-1'>
              {advice.likelyCauses.map((cause) => (
                <li key={cause} className='flex items-start gap-2'>
                  <span
                    aria-hidden='true'
                    className='mt-[7px] size-[5px] flex-none rounded-full bg-muted-foreground/60'
                  />
                  <span className='line-clamp-1 min-w-0'>{cause}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className='mt-3.5'>
          <p className={SECTION_LABEL}>{id.advisor.latest.stepsLabel}</p>
          <ol className='flex flex-col gap-2'>
            {advice.suggestedActions.map((step, index) => (
              <li key={step} className='flex items-start gap-2.5'>
                <span
                  aria-hidden='true'
                  className='inline-flex size-[22px] flex-none items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary'
                >
                  {index + 1}
                </span>
                <span className='mt-0.5 line-clamp-2 min-w-0'>{step}</span>
              </li>
            ))}
          </ol>
        </div>
        <div
          aria-hidden='true'
          className='pointer-events-none absolute inset-x-0 bottom-0 h-6 bg-gradient-to-t from-card to-transparent'
        />
      </div>
      <p className='mt-3 border-t pt-3 text-xs text-muted-foreground'>
        {id.advisor.latest.note}
      </p>
    </>
  )
}

/** One advice read in full: what it is about, the likely causes and the steps. */
export function AdviceBody({ advice, compact = false }: AdviceBodyProps) {
  if (compact) return <CompactAdviceBody advice={advice} />

  return (
    <>
      <AdviceHeader advice={advice} />
      <p className='font-semibold'>{advice.summary}</p>
      {advice.likelyCauses.length > 0 && (
        <div className='mt-1.5 text-muted-foreground'>
          <p>{id.advisor.latest.cause}</p>
          <TextList items={advice.likelyCauses} />
        </div>
      )}
      <ol className='mt-2 flex list-decimal flex-col gap-1 ps-[18px]'>
        {advice.suggestedActions.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      <p className='mt-3 border-t pt-3 text-xs text-muted-foreground'>
        {id.advisor.latest.note}
      </p>
    </>
  )
}
