import { useState, useCallback } from 'react'
import { Search, CalendarDays, Filter } from 'lucide-react'
import { Input } from '@/components/ui/primitives'
import { Button } from '@/components/ui/button'
import { EventCard } from '@/components/events/EventCard'
import { CardSkeleton, EmptyState, ErrorState } from '@/components/ui/shared'
import { CreateEventModal } from '@/components/events/CreateEventModal'
import { useEvents } from '@/hooks/useEvents'
import { getErrorMessage } from '@/lib/utils'

const LIMIT = 9

export function EventsPage() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [upcomingOnly, setUpcomingOnly] = useState(false)

  // Debounce search input
  const handleSearch = useCallback((value: string) => {
    setSearch(value)
    setPage(1)
    clearTimeout((handleSearch as { timer?: ReturnType<typeof setTimeout> }).timer)
    const timer = setTimeout(() => setDebouncedSearch(value), 400)
    ;(handleSearch as { timer?: ReturnType<typeof setTimeout> }).timer = timer
  }, [])

  const { data, isLoading, error } = useEvents({
    page,
    limit: LIMIT,
    search: debouncedSearch || undefined,
    upcoming_only: upcomingOnly || undefined,
  })

  return (
    <div>
      <div className="page-header flex items-end justify-between">
        <div>
          <h1 className="page-title">Events</h1>
          <p className="page-subtitle">
            {data ? `${data.total} event${data.total !== 1 ? 's' : ''}` : 'Manage all events'}
          </p>
        </div>
        <CreateEventModal />
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3 mb-6">
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            placeholder="Search events…"
            value={search}
            onChange={e => handleSearch(e.target.value)}
            className="pl-9 h-8 text-sm"
          />
        </div>
        <Button
          variant={upcomingOnly ? 'default' : 'outline'}
          size="sm"
          onClick={() => { setUpcomingOnly(p => !p); setPage(1) }}
          className="h-8 gap-1.5 text-xs"
        >
          <CalendarDays className="w-3.5 h-3.5" />
          Upcoming only
        </Button>
      </div>

      {/* Grid */}
      {error ? (
        <ErrorState message={getErrorMessage(error)} />
      ) : isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => <CardSkeleton key={i} />)}
        </div>
      ) : !data?.items.length ? (
        <EmptyState
          icon={<CalendarDays className="w-5 h-5" />}
          title={debouncedSearch ? `No events matching "${debouncedSearch}"` : 'No events yet'}
          description={debouncedSearch ? 'Try a different search term' : 'Create your first event to get started'}
          action={!debouncedSearch ? <CreateEventModal /> : undefined}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {data.items.map(event => (
              <EventCard key={event.id} event={event} />
            ))}
          </div>

          {/* Pagination */}
          {data.pages > 1 && (
            <div className="flex items-center justify-between mt-8 pt-6 border-t border-border">
              <p className="text-sm text-muted-foreground">
                Page {page} of {data.pages} · {data.total} events
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => p - 1)}
                  disabled={page <= 1}
                >
                  Previous
                </Button>
                {/* Page numbers */}
                <div className="flex gap-1">
                  {[...Array(Math.min(data.pages, 5))].map((_, i) => {
                    const p = i + 1
                    return (
                      <Button
                        key={p}
                        variant={p === page ? 'default' : 'outline'}
                        size="sm"
                        className="w-8 h-8 p-0"
                        onClick={() => setPage(p)}
                      >
                        {p}
                      </Button>
                    )
                  })}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => p + 1)}
                  disabled={page >= data.pages}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
