<script setup lang="ts">
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'

withDefaults(
  defineProps<{
    open: boolean
    title: string
    message: string
    confirmLabel?: string
    loading?: boolean
  }>(),
  {
    confirmLabel: 'Delete',
    loading: false,
  },
)

const emit = defineEmits<{
  close: []
  confirm: []
}>()
</script>

<template>
  <BaseModal :open="open" :title="title" max-width-class="max-w-md" @close="emit('close')">
    <p class="font-body text-body-md text-on-surface-variant">{{ message }}</p>

    <template #footer>
      <button
        type="button"
        :disabled="loading"
        class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
        @click="emit('close')"
      >
        Cancel
      </button>
      <button
        type="button"
        :disabled="loading"
        class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer disabled:opacity-60"
        @click="emit('confirm')"
      >
        <LoadingSpinner v-if="loading" inline />
        <span>{{ confirmLabel }}</span>
      </button>
    </template>
  </BaseModal>
</template>
