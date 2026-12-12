<script setup lang="ts">
import { useToast } from '@/composables/useToast'

const { toasts, dismissToast } = useToast()

function toastStyle(type: 'success' | 'error' | 'info'): string {
  if (type === 'success') {
    return 'bg-surface-container-lowest border-primary text-on-surface'
  }
  if (type === 'error') {
    return 'bg-error-container border-error text-on-error-container'
  }
  return 'bg-secondary-container border-secondary text-on-secondary-container'
}

function toastIcon(type: 'success' | 'error' | 'info'): string {
  if (type === 'success') return 'check_circle'
  if (type === 'error') return 'error'
  return 'info'
}
</script>

<template>
  <div
    class="fixed bottom-gutter-md right-gutter-md z-50 flex flex-col gap-gutter-sm max-w-sm w-[calc(100vw-2rem)] pointer-events-none"
    aria-live="polite"
  >
    <div
      v-for="toast in toasts"
      :key="toast.id"
      :class="[
        'cn-toast-enter pointer-events-auto border rounded-md px-gutter-md py-gutter-sm flex items-start justify-between gap-gutter-sm',
        toastStyle(toast.type),
      ]"
      role="alert"
    >
      <div class="flex items-start gap-gutter-sm min-w-0">
        <span class="material-symbols-outlined text-title-md shrink-0 mt-0.5" aria-hidden="true">
          {{ toastIcon(toast.type) }}
        </span>
        <p class="font-body text-body-sm break-words">{{ toast.message }}</p>
      </div>
      <button
        type="button"
        class="shrink-0 p-gutter-xs rounded-sm hover:bg-surface-container cursor-pointer"
        aria-label="Dismiss notification"
        @click="dismissToast(toast.id)"
      >
        <span class="material-symbols-outlined text-title-md" aria-hidden="true">close</span>
      </button>
    </div>
  </div>
</template>
