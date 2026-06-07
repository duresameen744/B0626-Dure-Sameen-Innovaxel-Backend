import { useState } from 'react'
import { Plus, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input, Label } from '@/components/ui/primitives'
import {
  Dialog, DialogContent, DialogHeader,
  DialogTitle, DialogDescription
} from '@/components/ui/dialog'
import { useCreateEvent } from '@/hooks/useEvents'
import { useToast } from '@/components/ui/toast'
import { getErrorMessage } from '@/lib/utils'
import type { EventCreate } from '@/types'

// Minimal form hook without react-hook-form dependency
function useField(initial: string) {
  const [value, setValue] = useState(initial)
  const [error, setError] = useState('')
  return { value, error, setError, onChange: (e: React.ChangeEvent<HTMLInputElement>) => { setValue(e.target.value); setError('') } }
}

export function CreateEventModal() {
  const [open, setOpen] = useState(false)
  const { mutateAsync, isPending } = useCreateEvent()
  const { toast } = useToast()

  const name = useField('')
  const seats = useField('')
  const date = useField('')

  // Get tomorrow as min date
  const tomorrow = new Date()
  tomorrow.setDate(tomorrow.getDate() + 1)
  const minDate = tomorrow.toISOString().slice(0, 16)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    let valid = true

    if (!name.value.trim()) { name.setError('Event name is required'); valid = false }
    const seatsNum = parseInt(seats.value)
    if (!seats.value || isNaN(seatsNum) || seatsNum < 1) { seats.setError('Must be at least 1'); valid = false }
    if (!date.value) { date.setError('Event date is required'); valid = false }

    if (!valid) return

    try {
      const payload: EventCreate = {
        name: name.value.trim(),
        total_seats: seatsNum,
        event_date: new Date(date.value).toISOString(),
      }
      await mutateAsync(payload)
      toast({ variant: 'success', title: 'Event created', description: `"${name.value}" is now live` })
      setOpen(false)
      // Reset
      name.onChange({ target: { value: '' } } as React.ChangeEvent<HTMLInputElement>)
      seats.onChange({ target: { value: '' } } as React.ChangeEvent<HTMLInputElement>)
      date.onChange({ target: { value: '' } } as React.ChangeEvent<HTMLInputElement>)
    } catch (err) {
      toast({ variant: 'destructive', title: 'Failed to create event', description: getErrorMessage(err) })
    }
  }

  return (
    <>
      <Button onClick={() => setOpen(true)} size="sm">
        <Plus className="w-4 h-4" />
        New event
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create new event</DialogTitle>
            <DialogDescription>
              Set up your event details. The date must be in the future.
            </DialogDescription>
          </DialogHeader>

          <form onSubmit={handleSubmit} className="space-y-4 mt-2">
            <div className="space-y-1.5">
              <Label htmlFor="name">Event name</Label>
              <Input
                id="name"
                placeholder="e.g. Python Summit 2025"
                value={name.value}
                onChange={name.onChange}
                disabled={isPending}
              />
              {name.error && <p className="text-xs text-destructive">{name.error}</p>}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="seats">Total seats</Label>
                <Input
                  id="seats"
                  type="number"
                  min="1"
                  placeholder="100"
                  value={seats.value}
                  onChange={seats.onChange}
                  disabled={isPending}
                />
                {seats.error && <p className="text-xs text-destructive">{seats.error}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="date">Event date</Label>
                <Input
                  id="date"
                  type="datetime-local"
                  min={minDate}
                  value={date.value}
                  onChange={date.onChange}
                  disabled={isPending}
                />
                {date.error && <p className="text-xs text-destructive">{date.error}</p>}
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="outline" onClick={() => setOpen(false)} disabled={isPending}>
                Cancel
              </Button>
              <Button type="submit" disabled={isPending}>
                {isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                Create event
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </>
  )
}
