import { Link } from 'react-router-dom'
import { CalendarDays, Users, ChevronRight } from 'lucide-react'
import { OccupancyBar, StatusBadge } from '@/components/ui/shared'
import { formatDate, cn } from '@/lib/utils'
import { getOccupancyPct } from '@/types'
import type { Event } from '@/types'

interface EventCardProps {
  event: Event
  className?: string
}

export function EventCard({ event, className }: EventCardProps) {
  const pct = getOccupancyPct(event)

  return (
    <Link
      to={`/events/${event.id}`}
      className={cn(
        'group block bg-card border border-border rounded-lg p-5 hover:border-primary/30 hover:shadow-sm transition-all animate-fade-in',
        className
      )}
    >
      <div className="flex items-start justify-between gap-3 mb-4">
        <div className="min-w-0 flex-1">
          <h3 className="font-medium text-sm leading-snug truncate group-hover:text-primary transition-colors">
            {event.name}
          </h3>
          <div className="flex items-center gap-1.5 mt-1.5 text-xs text-muted-foreground">
            <CalendarDays className="w-3 h-3 shrink-0" />
            {formatDate(event.event_date)}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <StatusBadge event={event} />
          <ChevronRight className="w-3.5 h-3.5 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
      </div>

      <OccupancyBar
        totalSeats={event.total_seats}
        activeRegistrations={event.total_registrations}
        waitlisted={event.waitlisted_count}
        size="sm"
        showLabels={false}
      />

      <div className="flex items-center justify-between mt-3 text-xs text-muted-foreground">
        <div className="flex items-center gap-1">
          <Users className="w-3 h-3" />
          <span>{event.total_registrations} / {event.total_seats}</span>
          {event.waitlisted_count > 0 && (
            <span className="text-violet-600">+{event.waitlisted_count} waitlist</span>
          )}
        </div>
        <span className="font-medium text-foreground">{pct}%</span>
      </div>
    </Link>
  )
}

// ─── Row variant for table display ───────────────────────────
export function EventRow({ event }: { event: Event }) {
  const pct = getOccupancyPct(event)

  return (
    <Link
      to={`/events/${event.id}`}
      className="flex items-center gap-4 px-4 py-3 hover:bg-accent/50 rounded-lg transition-colors group"
    >
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate group-hover:text-primary transition-colors">
          {event.name}
        </p>
        <p className="text-xs text-muted-foreground mt-0.5">{formatDate(event.event_date)}</p>
      </div>

      <div className="w-28 shrink-0">
        <OccupancyBar
          totalSeats={event.total_seats}
          activeRegistrations={event.total_registrations}
          showLabels={false}
          size="sm"
        />
      </div>

      <div className="w-12 text-right shrink-0">
        <span className="text-sm font-medium">{pct}%</span>
      </div>

      <div className="shrink-0">
        <StatusBadge event={event} />
      </div>

      <ChevronRight className="w-4 h-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity shrink-0" />
    </Link>
  )
}
