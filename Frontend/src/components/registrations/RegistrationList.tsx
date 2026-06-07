import { useState } from 'react'
import { User, Clock, Loader2, X, ListOrdered } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/shared'
import { useEventRegistrations, useCancelRegistration } from '@/hooks/useEvents'
import { useToast } from '@/components/ui/toast'
import { formatDateTime, getErrorMessage, cn } from '@/lib/utils'
import type { Registration } from '@/types'

interface RegistrationListProps {
  eventId: number
}

export function RegistrationList({ eventId }: RegistrationListProps) {
  const { data, isLoading, error } = useEventRegistrations(eventId)
  const { mutateAsync: cancel, isPending: cancelling } = useCancelRegistration()
  const { toast } = useToast()
  const [cancellingId, setCancellingId] = useState<number | null>(null)

  async function handleCancel(reg: Registration) {
    setCancellingId(reg.id)
    try {
      await cancel(reg.id)
      toast({ variant: 'success', title: 'Registration cancelled', description: `${reg.user_name} has been removed` })
    } catch (err) {
      toast({ variant: 'destructive', title: 'Failed to cancel', description: getErrorMessage(err) })
    } finally {
      setCancellingId(null)
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-2">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="flex items-center gap-3 px-3 py-2.5">
            <Skeleton className="w-7 h-7 rounded-full" />
            <div className="flex-1 space-y-1.5">
              <Skeleton className="h-3 w-1/3" />
              <Skeleton className="h-2.5 w-1/4" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (error) return <ErrorState message={getErrorMessage(error)} />

  const active = data?.filter(r => r.status === 'ACTIVE') ?? []
  const waitlisted = data?.filter(r => r.status === 'WAITLISTED') ?? []

  if (!data?.length) {
    return (
      <EmptyState
        icon={<ListOrdered className="w-5 h-5" />}
        title="No registrations yet"
        description="Users who register for this event will appear here"
      />
    )
  }

  return (
    <div className="space-y-5">
      {active.length > 0 && (
        <div>
          <p className="section-label">Active — {active.length}</p>
          <div className="space-y-0.5">
            {active.map(reg => (
              <RegistrationRow
                key={reg.id}
                reg={reg}
                onCancel={handleCancel}
                isCancelling={cancellingId === reg.id}
              />
            ))}
          </div>
        </div>
      )}

      {waitlisted.length > 0 && (
        <div>
          <p className="section-label flex items-center gap-2">
            Waitlist — {waitlisted.length}
            <span className="w-1.5 h-1.5 rounded-full bg-violet-500 inline-block" />
          </p>
          <div className="space-y-0.5">
            {waitlisted.map((reg, i) => (
              <RegistrationRow
                key={reg.id}
                reg={reg}
                position={i + 1}
                onCancel={handleCancel}
                isCancelling={cancellingId === reg.id}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function RegistrationRow({
  reg,
  position,
  onCancel,
  isCancelling,
}: {
  reg: Registration
  position?: number
  onCancel: (reg: Registration) => void
  isCancelling: boolean
}) {
  return (
    <div className={cn(
      'group flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-accent/50 transition-colors',
      reg.status === 'WAITLISTED' && 'opacity-80'
    )}>
      <div className={cn(
        'w-7 h-7 rounded-full flex items-center justify-center text-xs font-medium shrink-0',
        reg.status === 'ACTIVE'
          ? 'bg-primary/10 text-primary'
          : 'bg-violet-100 text-violet-700'
      )}>
        {position ? `#${position}` : <User className="w-3.5 h-3.5" />}
      </div>

      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate">{reg.user_name}</p>
        <div className="flex items-center gap-1 text-xs text-muted-foreground">
          <Clock className="w-2.5 h-2.5" />
          {formatDateTime(reg.registered_at)}
        </div>
      </div>

      <Button
        variant="ghost"
        size="icon"
        className="opacity-0 group-hover:opacity-100 h-7 w-7 text-muted-foreground hover:text-destructive transition-all"
        onClick={() => onCancel(reg)}
        disabled={isCancelling}
        title="Cancel registration"
      >
        {isCancelling ? (
          <Loader2 className="w-3.5 h-3.5 animate-spin" />
        ) : (
          <X className="w-3.5 h-3.5" />
        )}
      </Button>
    </div>
  )
}
