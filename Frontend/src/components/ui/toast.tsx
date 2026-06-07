import * as React from 'react'
import * as ToastPrimitive from '@radix-ui/react-toast'
import { X, CheckCircle2, AlertCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

const ToastProvider = ToastPrimitive.Provider
const ToastViewport = React.forwardRef<
  React.ElementRef<typeof ToastPrimitive.Viewport>,
  React.ComponentPropsWithoutRef<typeof ToastPrimitive.Viewport>
>(({ className, ...props }, ref) => (
  <ToastPrimitive.Viewport
    ref={ref}
    className={cn('fixed bottom-4 right-4 z-[100] flex flex-col gap-2 w-[380px]', className)}
    {...props}
  />
))
ToastViewport.displayName = ToastPrimitive.Viewport.displayName

type ToastVariant = 'default' | 'success' | 'destructive'

interface ToastProps extends React.ComponentPropsWithoutRef<typeof ToastPrimitive.Root> {
  variant?: ToastVariant
  title: string
  description?: string
}

const Toast = React.forwardRef<React.ElementRef<typeof ToastPrimitive.Root>, ToastProps>(
  ({ className, variant = 'default', title, description, ...props }, ref) => {
    const icons = {
      default: null,
      success: <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />,
      destructive: <AlertCircle className="h-4 w-4 text-red-500 shrink-0" />,
    }
    return (
      <ToastPrimitive.Root
        ref={ref}
        className={cn(
          'group pointer-events-auto relative flex items-start gap-3 w-full overflow-hidden rounded-lg border bg-background p-4 shadow-lg transition-all',
          'data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-80 data-[state=closed]:slide-out-to-right-full data-[state=open]:slide-in-from-bottom-5',
          variant === 'destructive' && 'border-red-200',
          variant === 'success' && 'border-emerald-200',
          className
        )}
        {...props}
      >
        {icons[variant]}
        <div className="flex-1 min-w-0">
          <ToastPrimitive.Title className="text-sm font-medium">{title}</ToastPrimitive.Title>
          {description && (
            <ToastPrimitive.Description className="text-xs text-muted-foreground mt-0.5">
              {description}
            </ToastPrimitive.Description>
          )}
        </div>
        <ToastPrimitive.Close className="shrink-0 opacity-50 hover:opacity-100 transition-opacity">
          <X className="h-3.5 w-3.5" />
        </ToastPrimitive.Close>
      </ToastPrimitive.Root>
    )
  }
)
Toast.displayName = 'Toast'

// ─── Toast Context ────────────────────────────────────────────
interface ToastItem { id: string; variant: ToastVariant; title: string; description?: string }

const ToastContext = React.createContext<{
  toast: (opts: Omit<ToastItem, 'id'>) => void
}>({ toast: () => {} })

export function ToastRoot({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = React.useState<ToastItem[]>([])

  const toast = React.useCallback((opts: Omit<ToastItem, 'id'>) => {
    const id = Math.random().toString(36).slice(2)
    setToasts(p => [...p, { id, ...opts }])
    setTimeout(() => setToasts(p => p.filter(t => t.id !== id)), 4000)
  }, [])

  return (
    <ToastContext.Provider value={{ toast }}>
      <ToastProvider>
        {children}
        {toasts.map(t => (
          <Toast key={t.id} variant={t.variant} title={t.title} description={t.description} />
        ))}
        <ToastViewport />
      </ToastProvider>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return React.useContext(ToastContext)
}
