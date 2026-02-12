import { createContext, useContext, useState, useCallback, ReactNode, useEffect } from 'react'
import { useAppSelector, useAppDispatch } from '@/store/hooks'
import { addNotification } from '@/store/slices/notificationsSlice'
import Toast, { Toast as ToastType, ToastVariant } from './Toast'

interface ToastContextType {
  showToast: (message: string, variant?: ToastVariant, duration?: number) => void
}

const ToastContext = createContext<ToastContextType | undefined>(undefined)

export const useToast = () => {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast must be used within ToastProvider')
  }
  return context
}

interface ToastProviderProps {
  children: ReactNode
}

export const ToastProvider = ({ children }: ToastProviderProps) => {
  const [toasts, setToasts] = useState<ToastType[]>([])
  const dispatch = useAppDispatch()
  const { lastMessage } = useAppSelector((state) => state.websocket)
  const { user } = useAppSelector((state) => state.auth)

  const showToast = useCallback((message: string, variant: ToastVariant = 'info', duration = 5000) => {
    const id = Math.random().toString(36).substring(7)
    const newToast: ToastType = { id, message, variant, duration }
    setToasts((prev) => [...prev, newToast])
  }, [])

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id))
  }, [])

  // Listen to WebSocket messages for notifications
  useEffect(() => {
    if (!lastMessage || !user) return

    // Check if message is a notification (from notification service)
    const isNotification = lastMessage.type === 'notification' || 
                          (lastMessage.eventType && 
                           (lastMessage.eventType.includes('user.') || 
                            lastMessage.eventType.includes('workout.') || 
                            lastMessage.eventType.includes('event.') ||
                            lastMessage.eventType.includes('challenge.')))
    
    if (isNotification) {
      const eventType = lastMessage.eventType || lastMessage.type
      const data = lastMessage.data || lastMessage

      // Only show toast if notification is for current user
      if (data.userId === user.user_id || data.user_id === user.user_id) {
        // Get message from notification
        const message = data.message || data.body || getDefaultMessage(eventType)
        
        // Determine toast variant based on event type
        const variant: ToastVariant = 
          eventType.includes('error') || eventType.includes('failed') || eventType.includes('rejected') ? 'error' :
          eventType.includes('success') || eventType.includes('completed') || eventType.includes('finished') || eventType.includes('registered') || eventType.includes('approved') || eventType.includes('joined') || eventType.includes('created') || eventType.includes('ranked') ? 'success' :
          eventType.includes('warning') ? 'warning' :
          'info'

        // Show toast with message
        showToast(message, variant)

        // Add notification to store if it has notification structure
        if (data.notification_id) {
          dispatch(addNotification({
            id: 0,
            notification_id: data.notification_id,
            event_type: eventType,
            channel: data.channel || 'in_app',
            status: data.status || 'sent',
            created_at: new Date().toISOString(),
            payload: data.payload || data
          }))
        }
      }
    }
  }, [lastMessage, user, showToast, dispatch])

  const getDefaultMessage = (eventType: string): string => {
    const messages: Record<string, string> = {
      'user.registered': 'Your account has been successfully created!',
      'workout.created': 'Your workout plan has been created! Start tracking your progress.',
      'workout.finished': 'Congratulations! You\'ve completed your workout.',
      'event.joined': 'You\'ve successfully joined the event!',
      'challenge.created': 'Company challenge created successfully!',
      'challenge.approved': 'Your challenge participation has been approved!',
      'challenge.rejected': 'Your challenge participation has been rejected.',
      'event.created': 'Competitive event created successfully!',
      'event.joined.competition': 'You\'ve successfully joined the competitive event!',
      'event.ranked': 'Event rankings updated!',
    }
    return messages[eventType] || 'You have a new notification'
  }

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div className="fixed top-4 right-4 z-50 flex flex-col gap-2 pointer-events-none">
        {toasts.map((toast) => (
          <div key={toast.id} className="pointer-events-auto">
            <Toast toast={toast} onClose={removeToast} />
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
