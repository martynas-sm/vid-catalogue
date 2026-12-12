import { ref } from 'vue'

export type ToastType = 'success' | 'error' | 'info'

export interface ToastItem {
  id: number
  message: string
  type: ToastType
}

const toasts = ref<ToastItem[]>([])
let nextId = 1

export function useToast() {
  const dismissToast = (id: number) => {
    toasts.value = toasts.value.filter((item) => item.id !== id)
  }

  const showToast = (message: string, type: ToastType = 'info', durationMs = 4500) => {
    const id = nextId++
    toasts.value = [...toasts.value, { id, message, type }]
    if (durationMs > 0) {
      window.setTimeout(() => {
        dismissToast(id)
      }, durationMs)
    }
    return id
  }

  return {
    toasts,
    showToast,
    dismissToast,
  }
}
