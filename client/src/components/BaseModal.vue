<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    maxWidthClass?: string
  }>(),
  {
    maxWidthClass: 'max-w-lg',
  },
)

const emit = defineEmits<{
  close: []
}>()

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && props.open) {
    emit('close')
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div
    v-if="open"
    class="fixed inset-0 z-40 flex items-center justify-center bg-on-surface/50 p-gutter-md overflow-y-auto"
    role="dialog"
    aria-modal="true"
    :aria-label="title"
    @click.self="emit('close')"
  >
    <div
      :class="[
        'cn-modal-enter w-full bg-surface-container-lowest border border-outline-variant rounded-md flex flex-col',
        maxWidthClass,
      ]"
    >
      <header class="px-gutter-md py-gutter-sm bg-surface-container-low border-b border-outline-variant flex items-center justify-between gap-gutter-sm">
        <h2 class="font-headline text-headline-md text-on-surface">{{ title }}</h2>
        <button
          type="button"
          class="p-gutter-xs text-on-surface-variant hover:text-on-surface hover:bg-surface-container rounded-sm cursor-pointer"
          aria-label="Close modal"
          @click="emit('close')"
        >
          <span class="material-symbols-outlined text-title-md" aria-hidden="true">close</span>
        </button>
      </header>

      <div class="p-gutter-md">
        <slot />
      </div>

      <footer
        v-if="$slots.footer"
        class="px-gutter-md py-gutter-sm bg-surface-container-low border-t border-outline-variant flex items-center justify-end gap-gutter-sm"
      >
        <slot name="footer" />
      </footer>
    </div>
  </div>
</template>
