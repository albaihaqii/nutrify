import { id } from '@/locales/id'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/empty-state'
import { useModelReport } from '@/features/models/api/models-queries'

const percent = new Intl.NumberFormat('id-ID', {
  style: 'percent',
  maximumFractionDigits: 1,
})

const METRICS = ['accuracy', 'f1'] as const

// The accuracies come from the final evaluation (roadmap step 5c), on the held-out test set.
export function ModelAccuracyCard() {
  const { data } = useModelReport()
  const models = data?.models ?? []
  const copy = id.dashboard.models

  return (
    <Card className='gap-0 p-5 shadow-none'>
      <div className='mb-4'>
        <h2 className='text-[15px] font-semibold'>{copy.title}</h2>
        {models.length > 0 && data && (
          <p className='text-xs text-muted-foreground'>
            {copy.testNote.replace('{count}', String(data.testSize))}
          </p>
        )}
      </div>
      {models.length === 0 ? (
        <EmptyState
          fill
          title={id.dashboard.noData}
          className='min-h-[200px]'
        />
      ) : (
        <ul className='flex flex-col gap-4'>
          {models.map((model) => (
            <li key={model.id}>
              <div className='mb-1.5 flex items-center justify-between text-sm'>
                <span className='font-semibold'>
                  {id.models.names[model.id]}
                </span>
                {model.role === 'primary' && (
                  <span className='text-xs text-muted-foreground'>
                    {id.models.roles.primary}
                  </span>
                )}
              </div>
              {METRICS.map((key) => (
                <div key={key} className='mb-1 flex items-center gap-2 text-xs'>
                  <span className='w-14 shrink-0 text-muted-foreground'>
                    {copy.metrics[key]}
                  </span>
                  <div
                    className='h-2 flex-1 overflow-hidden rounded-full bg-muted'
                    role='img'
                    aria-label={`${copy.metrics[key]} ${id.models.names[model.id]} ${percent.format(model.metrics[key])}`}
                  >
                    <div
                      className={
                        model.role === 'primary'
                          ? 'h-full bg-primary'
                          : 'h-full bg-primary/50'
                      }
                      style={{ width: `${model.metrics[key] * 100}%` }}
                    />
                  </div>
                  <span className='w-12 shrink-0 text-right tabular-nums'>
                    {percent.format(model.metrics[key])}
                  </span>
                </div>
              ))}
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
