import { useState } from 'react'
import { CheckCircle2, Clock, Loader2, UserPlus, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input, Label } from '@/components/ui/primitives'
import { OccupancyBar, StatusBadge, ErrorState } from '@/components/ui/shared'
import { useEvents, useRegister } from '@/hooks/useEvents'
import { useToast } from '@/components/ui/toast'
import { formatDate, getErrorMessage, cn } from '@/lib/utils'
import type { Registration, Event } from '@/types'

type Result = { registration: Registration; event: Event } | null

export function RegisterPage() {
  const [userName, setUserName] = useState('')
  const [selectedEventId, setSelectedEventId] = useState<number | null>(null)
  const [result, setResult] = useState<Result>(null)
  const [nameError, setNameError] = useState('')

  const { data: eventsData, isLoading: eventsLoading, error: eventsError } = useEvents({
    upcoming_only: true,
    limit: 100,
  })
  const { mutateAsync: register, isPending } = useRegister()
  const { toast } = useToast()

  const selectedEvent = eventsData?.items.find(e => e.id === selectedEventId)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!userName.trim()) { setNameError('Name is required'); return }
    if (!selectedEventId) { toast({ variant: 'destructive', title: 'Select an event' }); return }

    try {
      const reg = await register({ user_name: userName.trim(), event_id: selectedEventId })
      setResult({ registration: reg, event: selectedEvent! })
      toast({
        variant: 'success',
        title: reg.status === 'ACTIVE' ? 'Registration confirmed!' : 'Added to waitlist',
        description: reg.status === 'ACTIVE'
          ? `${userName} is registered for ${selectedEvent?.name}`
          : `${userName} is #${(selectedEvent?.waitlisted_count ?? 0) + 1} on the waitlist`,
      })
    } catch (err) {
      toast({ variant: 'destructive', title: 'Registration failed', description: getErrorMessage(err) })
    }
  }

  function reset() {
    setResult(null)
    setUserName('')
    setSelectedEventId(null)
    setNameError('')
  }

  // ─── Success State ─────────────────────────────────────────
  if (result) {
    const isWaitlisted = result.registration.status === 'WAITLISTED'
    return (
      <div className="max-w-md mx-auto pt-8">
        <div className={cn(
          'border rounded-lg p-8 text-center space-y-4',
          isWaitlisted ? 'border-violet-200 bg-violet-50/50' : 'border-emerald-200 bg-emerald-50/50'
        )}>
          <div className={cn(
            'w-14 h-14 rounded-full flex items-center justify-center mx-auto',
            isWaitlisted ? 'bg-violet-100' : 'bg-emerald-100'
          )}>
            {isWaitlisted
              ? <Clock className="w-6 h-6 text-violet-700" />
              : <CheckCircle2 className="w-6 h-6 text-emerald-700" />
            }
          </div>

          <div>
            <h2 className="text-lg font-semibold">
              {isWaitlisted ? 'Added to waitlist' : 'Registration confirmed!'}
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              {isWaitlisted
                ? `${result.registration.user_name} is on the waitlist for ${result.event.name} and will be notified when a seat opens.`
                : `${result.registration.user_name} is registered for ${result.event.name}.`
              }
            </p>
          </div>

          {/* Details */}
          <div className="bg-background rounded-md border border-border p-4 text-left space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Registration ID</span>
              <span className="font-mono text-xs font-medium">#{result.registration.id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Status</span>
              <span className={cn(
                'font-medium text-xs',
                isWaitlisted ? 'text-violet-700' : 'text-emerald-700'
              )}>
                {result.registration.status}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Event</span>
              <span className="font-medium">{result.event.name}</span>
            </div>
          </div>

          <div className="flex gap-3 pt-2">
            <Button variant="outline" className="flex-1" onClick={reset}>
              Register another
            </Button>
          </div>
        </div>
      </div>
    )
  }

  // ─── Form ─────────────────────────────────────────────────
  return (
    <div className="max-w-lg">
      <div className="page-header">
        <h1 className="page-title">Register user</h1>
        <p className="page-subtitle">Register a participant for an upcoming event</p>
      </div>

      {eventsError && <ErrorState message={getErrorMessage(eventsError)} />}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Name */}
        <div className="space-y-1.5">
          <Label htmlFor="user-name">Participant name</Label>
          <Input
            id="user-name"
            placeholder="e.g. Dure Sameen"
            value={userName}
            onChange={e => { setUserName(e.target.value); setNameError('') }}
            disabled={isPending}
          />
          {nameError && (
            <p className="text-xs text-destructive flex items-center gap-1">
              <AlertCircle className="w-3 h-3" /> {nameError}
            </p>
          )}
        </div>

        {/* Event selection */}
        <div className="space-y-2">
          <Label>Select event</Label>
          {eventsLoading ? (
            <div className="space-y-2">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-20 rounded-lg border border-border animate-pulse bg-secondary" />
              ))}
            </div>
          ) : !eventsData?.items.length ? (
            <div className="rounded-lg border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
              No upcoming events available. Create an event first.
            </div>
          ) : (
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {eventsData.items.map(event => (
                <button
                  key={event.id}
                  type="button"
                  onClick={() => setSelectedEventId(event.id)}
                  disabled={isPending}
                  className={cn(
                    'w-full text-left rounded-lg border p-4 transition-all',
                    selectedEventId === event.id
                      ? 'border-primary bg-primary/5 ring-1 ring-primary/20'
                      : 'border-border hover:border-primary/30 hover:bg-accent/50'
                  )}
                >
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="min-w-0">
                      <p className="text-sm font-medium truncate">{event.name}</p>
                      <p className="text-xs text-muted-foreground mt-0.5">{formatDate(event.event_date)}</p>
                    </div>
                    <StatusBadge event={event} />
                  </div>
                  <OccupancyBar
                    totalSeats={event.total_seats}
                    activeRegistrations={event.total_registrations}
                    waitlisted={event.waitlisted_count}
                    size="sm"
                    showLabels={false}
                  />
                  <div className="flex justify-between mt-1.5 text-xs text-muted-foreground">
                    <span>{event.total_registrations}/{event.total_seats} seats</span>
                    {event.waitlisted_count > 0 && (
                      <span className="text-violet-600">{event.waitlisted_count} waitlisted</span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <Button
          type="submit"
          disabled={isPending || !selectedEventId || !userName.trim()}
          className="w-full"
        >
          {isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Registering…</>
          ) : (
            <><UserPlus className="w-4 h-4" /> Register participant</>
          )}
        </Button>
      </form>
    </div>
  )
}
