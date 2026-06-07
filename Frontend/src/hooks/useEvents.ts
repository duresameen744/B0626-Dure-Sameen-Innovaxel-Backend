import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { eventsApi, registrationsApi } from '@/lib/api'
import type { EventCreate, RegistrationCreate } from '@/types'

// ─── Query Keys ───────────────────────────────────────────────
export const queryKeys = {
  events: (params?: object) => ['events', params] as const,
  event: (id: number) => ['events', id] as const,
  eventStats: (id: number) => ['events', id, 'stats'] as const,
  eventRegistrations: (id: number) => ['events', id, 'registrations'] as const,
}

// ─── Events Hooks ─────────────────────────────────────────────
export function useEvents(params?: {
  page?: number
  limit?: number
  search?: string
  upcoming_only?: boolean
}) {
  return useQuery({
    queryKey: queryKeys.events(params),
    queryFn: () => eventsApi.list(params).then(r => r.data),
    staleTime: 30_000,
  })
}

export function useEvent(id: number) {
  return useQuery({
    queryKey: queryKeys.event(id),
    queryFn: () => eventsApi.get(id).then(r => r.data),
    enabled: !!id,
  })
}

export function useEventStats(id: number) {
  return useQuery({
    queryKey: queryKeys.eventStats(id),
    queryFn: () => eventsApi.stats(id).then(r => r.data),
    enabled: !!id,
    refetchInterval: 15_000, // Live updates every 15s
  })
}

export function useEventRegistrations(id: number) {
  return useQuery({
    queryKey: queryKeys.eventRegistrations(id),
    queryFn: () => eventsApi.registrations(id).then(r => r.data),
    enabled: !!id,
  })
}

export function useCreateEvent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: EventCreate) => eventsApi.create(data).then(r => r.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
    },
  })
}

// ─── Registration Hooks ───────────────────────────────────────
export function useRegister() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: RegistrationCreate) =>
      registrationsApi.create(data).then(r => r.data),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
      queryClient.invalidateQueries({
        queryKey: queryKeys.eventRegistrations(variables.event_id),
      })
    },
  })
}

export function useCancelRegistration() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) =>
      registrationsApi.cancel(id).then(r => r.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
    },
  })
}

// ─── Dashboard Stats ──────────────────────────────────────────
export function useDashboardStats() {
  return useQuery({
    queryKey: queryKeys.events({ limit: 100 }),
    queryFn: () => eventsApi.list({ limit: 100 }).then(r => r.data),
    select: (data) => ({
      totalEvents: data.total,
      activeRegistrations: data.items.reduce((s, e) => s + e.total_registrations, 0),
      waitlistedUsers: data.items.reduce((s, e) => s + e.waitlisted_count, 0),
      avgOccupancy: data.items.length > 0
        ? Math.round(
            data.items.reduce((s, e) =>
              s + (e.total_seats > 0 ? (e.total_registrations / e.total_seats) * 100 : 0), 0
            ) / data.items.length
          )
        : 0,
      recentEvents: data.items.slice(0, 6),
    }),
    staleTime: 30_000,
  })
}
