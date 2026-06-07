import { Link } from 'react-router-dom'
import { CalendarDays, Users, Clock, TrendingUp, ArrowRight, RefreshCw } from 'lucide-react'
import { StatCard, ErrorState, Skeleton, OccupancyBar } from '@/components/ui/shared'
import { StatusBadge } from '@/components/ui/shared'
import { Button } from '@/components/ui/button'
import { useDashboardStats } from '@/hooks/useEvents'
import { formatDate } from '@/lib/utils'

function StatsSkeleton() {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {[...Array(4)].map((_, i) => (
        <div key={i} className="stat-card space-y-3">
          <div className="flex justify-between">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="h-8 w-8 rounded-md" />
          </div>
          <Skeleton className="h-7 w-16" />
        </div>
      ))}
    </div>
  )
}

export function DashboardPage() {
  const { data, isLoading, error, refetch, isFetching } = useDashboardStats()

  return (
    <div>
      <div className="page-header flex items-end justify-between">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Overview of your event registration system</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
          <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {/* Stats Grid */}
      {isLoading ? (
        <StatsSkeleton />
      ) : error ? (
        <ErrorState message="Could not connect to API. Make sure the backend is running on port 8000." />
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Total events"
            value={data?.totalEvents ?? 0}
            icon={<CalendarDays className="w-4 h-4" />}
          />
          <StatCard
            label="Active registrations"
            value={data?.activeRegistrations ?? 0}
            icon={<Users className="w-4 h-4" />}
          />
          <StatCard
            label="Waitlisted"
            value={data?.waitlistedUsers ?? 0}
            sub="Pending seat availability"
            icon={<Clock className="w-4 h-4" />}
          />
          <StatCard
            label="Avg. occupancy"
            value={`${data?.avgOccupancy ?? 0}%`}
            sub="Across all events"
            icon={<TrendingUp className="w-4 h-4" />}
          />
        </div>
      )}

      {/* Recent Events Table */}
      <div className="mt-10">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold">Recent events</h2>
          <Link to="/events">
            <Button variant="ghost" size="sm" className="text-muted-foreground gap-1.5">
              View all
              <ArrowRight className="w-3.5 h-3.5" />
            </Button>
          </Link>
        </div>

        {isLoading ? (
          <div className="space-y-1">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="flex items-center gap-4 px-4 py-3">
                <Skeleton className="h-4 flex-1" />
                <Skeleton className="h-2 w-28" />
                <Skeleton className="h-4 w-12" />
                <Skeleton className="h-5 w-20 rounded-full" />
              </div>
            ))}
          </div>
        ) : !data?.recentEvents?.length ? (
          <div className="border border-border rounded-lg">
            <div className="text-center py-12 text-sm text-muted-foreground">
              No events yet.{' '}
              <Link to="/events" className="text-primary hover:underline">
                Create your first event →
              </Link>
            </div>
          </div>
        ) : (
          <div className="border border-border rounded-lg overflow-hidden">
            {/* Header */}
            <div className="grid grid-cols-[1fr_140px_60px_120px] gap-4 px-4 py-2.5 border-b border-border bg-secondary/40">
              <span className="text-xs font-medium text-muted-foreground">Event</span>
              <span className="text-xs font-medium text-muted-foreground">Occupancy</span>
              <span className="text-xs font-medium text-muted-foreground text-right">Fill %</span>
              <span className="text-xs font-medium text-muted-foreground">Status</span>
            </div>

            {data.recentEvents.map((event, i) => (
              <Link
                key={event.id}
                to={`/events/${event.id}`}
                className="grid grid-cols-[1fr_140px_60px_120px] gap-4 items-center px-4 py-3 hover:bg-accent/50 transition-colors group border-b border-border/50 last:border-0"
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium truncate group-hover:text-primary transition-colors">
                    {event.name}
                  </p>
                  <p className="text-xs text-muted-foreground">{formatDate(event.event_date)}</p>
                </div>
                <div>
                  <OccupancyBar
                    totalSeats={event.total_seats}
                    activeRegistrations={event.total_registrations}
                    showLabels={false}
                    size="sm"
                  />
                </div>
                <div className="text-right">
                  <span className="text-sm font-medium">
                    {event.total_seats > 0
                      ? Math.round((event.total_registrations / event.total_seats) * 100)
                      : 0}%
                  </span>
                </div>
                <div>
                  <StatusBadge event={event} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
