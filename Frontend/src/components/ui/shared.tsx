import { cn } from '@/lib/utils'
import type { Event, EventStatus } from '@/types'
import { getEventStatus } from '@/types'

// ─── Stat Card ────────────────────────────────────────────────
interface StatCardProps {
  label: string
  value: string | number
  sub?: string
  icon: React.ReactNode
  trend?: 'up' | 'down' | 'neutral'
}

export function StatCard({ label, value, sub, icon }: StatCardProps) {
  return (
    <div className="stat-card flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted-foreground uppercase tracking-widest">
          {label}
        </span>
        <div className="w-8 h-8 rounded-md bg-secondary flex items-center justify-center text-muted-foreground">
          {icon}
        </div>
      </div>
      <div>
        <p className="text-2xl font-semibold tracking-tight">{value}</p>
        {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

// ─── Occupancy Progress Bar ───────────────────────────────────
interface OccupancyBarProps {
  totalSeats: number
  activeRegistrations: number
  waitlisted?: number
  showLabels?: boolean
  size?: 'sm' | 'md'
}

export function OccupancyBar({
  totalSeats,
  activeRegistrations,
  waitlisted = 0,
  showLabels = true,
  size = 'md',
}: OccupancyBarProps) {
  const pct = totalSeats > 0 ? Math.min((activeRegistrations / totalSeats) * 100, 100) : 0
  const barColor =
    pct >= 100 ? 'bg-red-500' :
    pct >= 80  ? 'bg-orange-500' :
    pct >= 60  ? 'bg-amber-500' :
    'bg-emerald-500'

  return (
    <div className="space-y-1.5">
      {showLabels && (
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>{activeRegistrations} registered</span>
          <span>{totalSeats} seats{waitlisted > 0 ? ` · ${waitlisted} waitlisted` : ''}</span>
        </div>
      )}
      <div className={cn('w-full bg-secondary rounded-full overflow-hidden', size === 'sm' ? 'h-1.5' : 'h-2')}>
        <div
          className={cn('h-full rounded-full transition-all duration-500', barColor)}
          style={{ width: `${pct}%` }}
        />
      </div>
      {showLabels && (
        <p className="text-xs text-muted-foreground">{Math.round(pct)}% occupied</p>
      )}
    </div>
  )
}

// ─── Status Badge ─────────────────────────────────────────────
const statusConfig: Record<EventStatus, { label: string; className: string; dot: string }> = {
  open:          { label: 'Open',          className: 'bg-emerald-50 text-emerald-700 border-emerald-100', dot: 'bg-emerald-500' },
  almost_full:   { label: 'Almost full',   className: 'bg-amber-50 text-amber-700 border-amber-100',       dot: 'bg-amber-500' },
  full:          { label: 'Full',          className: 'bg-red-50 text-red-700 border-red-100',             dot: 'bg-red-500' },
  waitlist_active: { label: 'Waitlist',    className: 'bg-violet-50 text-violet-700 border-violet-100',    dot: 'bg-violet-500' },
}

export function StatusBadge({ event }: { event: Event }) {
  const status = getEventStatus(event)
  const config = statusConfig[status]
  return (
    <span className={cn(
      'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium',
      config.className
    )}>
      <span className={cn('w-1.5 h-1.5 rounded-full', config.dot)} />
      {config.label}
    </span>
  )
}

// ─── Empty State ──────────────────────────────────────────────
export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode
  title: string
  description?: string
  action?: React.ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="w-12 h-12 rounded-full bg-secondary flex items-center justify-center text-muted-foreground mb-4">
        {icon}
      </div>
      <h3 className="text-sm font-medium">{title}</h3>
      {description && <p className="text-sm text-muted-foreground mt-1 max-w-xs">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

// ─── Skeleton ─────────────────────────────────────────────────
export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn('animate-pulse rounded-md bg-secondary', className)} />
  )
}

export function CardSkeleton() {
  return (
    <div className="border border-border rounded-lg p-5 space-y-3">
      <Skeleton className="h-4 w-2/3" />
      <Skeleton className="h-3 w-1/3" />
      <Skeleton className="h-2 w-full mt-4" />
      <div className="flex justify-between pt-1">
        <Skeleton className="h-3 w-16" />
        <Skeleton className="h-3 w-16" />
      </div>
    </div>
  )
}

// ─── Error State ──────────────────────────────────────────────
export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      <strong className="font-medium">Error:</strong> {message}
    </div>
  )
}
