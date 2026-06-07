import axios from 'axios'
import type {
  Event,
  EventCreate,
  EventListResponse,
  EventStats,
  Registration,
  RegistrationCreate,
} from '@/types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
})

// ─── Events ───────────────────────────────────────────────────

export const eventsApi = {
  list: (params?: {
    page?: number
    limit?: number
    search?: string
    upcoming_only?: boolean
    sort_by_date?: boolean
  }) => api.get<EventListResponse>('/events', { params }),

  get: (id: number) => api.get<Event>(`/events/${id}`),

  create: (data: EventCreate) => api.post<Event>('/events', data),

  stats: (id: number) => api.get<EventStats>(`/events/${id}/stats`),

  registrations: (id: number) => api.get<Registration[]>(`/events/${id}/registrations`),
}

// ─── Registrations ────────────────────────────────────────────

export const registrationsApi = {
  create: (data: RegistrationCreate) =>
    api.post<Registration>('/registrations', data),

  cancel: (id: number) =>
    api.delete<Registration>(`/registrations/${id}`),
}

// ─── Health ───────────────────────────────────────────────────

export const healthApi = {
  check: () => api.get<{ status: string; version: string }>('/health'),
}

export default api
