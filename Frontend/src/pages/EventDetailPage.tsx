import { useParams, Link } from 'react-router-dom'
import {
  ArrowLeft, CalendarDays, Users, Clock, BarChart3,
  TrendingUp, RefreshCw, AlertCircle
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { OccupancyBar, StatusBadge, Skeleton, ErrorState } from '@/components/ui/shared'
import { RegistrationList } from '@/components/registrations/RegistrationList'
import { useEvent, useEventStats } from '@/hooks/useEvents'
import { formatDateTime, getErrorMessage } from '@/lib/utils'

function StatItem({ label, value, sub, className }: {
  label: string; value: string | number; sub?: string; className?: string
}) {
  return (
    <div className={`text-center p-4 ${className}`}>
      <p className="text-2xl font-semibold tracking-tight">{value}</p>
      <p className="text-xs font-medium text-muted-foreground mt-0.5">{label}</p>
      {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
    </div>
  )
}

export function EventDetailPage() {
  const { id } = useParams<{ id: string }>()
  const eventId = Number(id)

  const { data: event, isLoading: eventLoading, error: eventError } = useEvent(eventId)
  const { data: stats, isLoading: statsLoading, refetch: refetchStats, isFetching } = useEventStats(eventId)

  if (eventLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-5 w-24" />
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-32 w-full rounded-lg" />
      </div>
    )
  }

  if (eventError || !event) {
    return <ErrorState message={getErrorMessage(eventError) || 'Event not found'} />
  }

  return (
    <div className="animate-fade-in">
      {/* Back */}
      <Link
        to="/events"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors mb-6"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        All events
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-8">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <h1 className="text-2xl font-semibold tracking-tight">{event.name}</h1>
            <StatusBadge event={event} />
          </div>
          <div className="flex items-center gap-4 text-sm text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <CalendarDays className="w-3.5 h-3.5" />
              {formatDateTime(event.event_date)}
            </span>
            <span className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5" />
              Created {formatDateTime(event.created_at)}
            </span>
          </div>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetchStats()}
          disabled={isFetching}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin' : ''}`} />
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left column — main info */}
        <div className="lg:col-span-2 space-y-6">

          {/* Occupancy Card */}
          <div className="border border-border rounded-lg p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm font-semibold flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-muted-foreground" />
                Seat occupancy
              </h2>
              <span className="text-2xl font-semibold">
                {stats ? `${Math.round(stats.occupancy_rate)}%` : '—'}
              </span>
            </div>
            <OccupancyBar
              totalSeats={event.total_seats}
              activeRegistrations={event.total_registrations}
              waitlisted={event.waitlisted_count}
              size="md"
            />

            {event.waitlisted_count > 0 && (
              <div className="mt-3 flex items-center gap-2 text-xs text-violet-700 bg-violet-50 rounded-md px-3 py-2">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {event.waitlisted_count} user{event.waitlisted_count !== 1 ? 's' : ''} on the waitlist
                — they'll be auto-promoted when a seat opens
              </div>
            )}
          </div>

          {/* Registrations */}
          <div className="border border-border rounded-lg p-5">
            <h2 className="text-sm font-semibold flex items-center gap-2 mb-4">
              <Users className="w-4 h-4 text-muted-foreground" />
              Registrations
            </h2>
            <RegistrationList eventId={eventId} />
          </div>
        </div>

        {/* Right column — stats panel */}
        <div className="space-y-4">
          {/* Stats */}
          <div className="border border-border rounded-lg overflow-hidden">
            <div className="px-5 py-3 border-b border-border bg-secondary/40">
              <h2 className="text-xs font-medium text-muted-foreground uppercase tracking-widest flex items-center gap-2">
                <TrendingUp className="w-3.5 h-3.5" />
                Statistics
              </h2>
            </div>

            {statsLoading ? (
              <div className="p-4 space-y-3">
                {[...Array(5)].map((_, i) => <Skeleton key={i} className="h-8 w-full" />)}
              </div>
            ) : stats ? (
              <div className="divide-y divide-border/50">
                <StatItem label="Total seats" value={stats.total_seats} />
                <StatItem label="Active" value={stats.active_registrations} className="text-emerald-700" />
                <StatItem label="Available" value={stats.available_seats} />
                <StatItem
                  label="Waitlisted"
                  value={stats.waitlisted_registrations}
                  className={stats.waitlisted_registrations > 0 ? 'text-violet-700' : ''}
                />
                <StatItem label="Cancelled" value={stats.cancelled_registrations} className="text-muted-foreground" />
                <StatItem
                  label="Occupancy rate"
                  value={`${Math.round(stats.occupancy_rate)}%`}
                  className="font-medium"
                />
              </div>
            ) : null}
          </div>

          {/* Quick actions */}
          <div className="border border-border rounded-lg p-4">
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-widest mb-3">
              Quick action
            </p>
            <Link to="/register">
              <Button className="w-full" size="sm">
                <Users className="w-3.5 h-3.5" />
                Register a user
              </Button>
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
