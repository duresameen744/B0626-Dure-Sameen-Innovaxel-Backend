// ─── Event Types ───────────────────────────────────────────────
export interface Event {
  id: number
  name: string
  total_seats: number
  event_date: string
  created_at: string
  available_seats: number
  total_registrations: number
  waitlisted_count: number
}

export interface EventCreate {
  name: string
  total_seats: number
  event_date: string
}

export interface EventListResponse {
  items: Event[]
  total: number
  page: number
  limit: number
  pages: number
}

export interface EventStats {
  event_id: number
  event_name: string
  total_seats: number
  active_registrations: number
  cancelled_registrations: number
  waitlisted_registrations: number
  available_seats: number
  occupancy_rate: number
}

// ─── Registration Types ────────────────────────────────────────
export type RegistrationStatus = 'ACTIVE' | 'CANCELLED' | 'WAITLISTED'

export interface Registration {
  id: number
  user_name: string
  event_id: number
  registered_at: string
  status: RegistrationStatus
}

export interface RegistrationCreate {
  user_name: string
  event_id: number
}

// ─── API Error ─────────────────────────────────────────────────
export interface ApiError {
  detail: string
  error_code?: string
}

// ─── Dashboard Computed Types ──────────────────────────────────
export interface DashboardStats {
  totalEvents: number
  activeRegistrations: number
  waitlistedUsers: number
  avgOccupancy: number
}

// ─── UI Helpers ────────────────────────────────────────────────
export type EventStatus = 'open' | 'almost_full' | 'full' | 'waitlist_active'

export function getEventStatus(event: Event): EventStatus {
  const occupancy = event.total_seats > 0
    ? (event.total_registrations / event.total_seats) * 100
    : 0

  if (event.available_seats === 0 && event.waitlisted_count > 0) return 'waitlist_active'
  if (event.available_seats === 0) return 'full'
  if (occupancy >= 80) return 'almost_full'
  return 'open'
}

export function getOccupancyPct(event: Event): number {
  if (event.total_seats === 0) return 0
  return Math.round((event.total_registrations / event.total_seats) * 100)
}
