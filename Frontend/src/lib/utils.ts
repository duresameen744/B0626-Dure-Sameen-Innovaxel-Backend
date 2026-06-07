import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, parseISO, isValid } from 'date-fns'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(dateString: string, fmt = 'MMM d, yyyy') {
  try {
    const date = parseISO(dateString)
    return isValid(date) ? format(date, fmt) : '—'
  } catch {
    return '—'
  }
}

export function formatDateTime(dateString: string) {
  return formatDate(dateString, 'MMM d, yyyy · h:mm a')
}

export function getErrorMessage(error: unknown): string {
  if (axios_isAxiosError(error)) {
    return error.response?.data?.detail || error.message || 'An error occurred'
  }
  if (error instanceof Error) return error.message
  return 'An unexpected error occurred'
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function axios_isAxiosError(error: any): error is { response?: { data?: { detail?: string } }; message: string } {
  return error && typeof error === 'object' && 'response' in error
}
