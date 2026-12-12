<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import type { Catalog, CatalogPayload } from '@/types/api'

const props = withDefaults(
  defineProps<{
    open: boolean
    catalog?: Catalog | null
    loading?: boolean
  }>(),
  {
    catalog: null,
    loading: false,
  },
)

const emit = defineEmits<{
  close: []
  save: [payload: CatalogPayload]
}>()

const name = ref('')
const description = ref('')
const isPublic = ref(true)
const errorMsg = ref('')

watch(
  () => [props.open, props.catalog] as const,
  ([isOpen, cat]) => {
    if (isOpen) {
      name.value = cat?.name ?? ''
      description.value = cat?.description ?? ''
      isPublic.value = cat?.is_public ?? true
      errorMsg.value = ''
    }
  },
  { immediate: true },
)

function handleSubmit() {
  const trimmedName = name.value.trim()
  if (!trimmedName) {
    errorMsg.value = 'Catalog title is required.'
    return
  }
  errorMsg.value = ''
  emit('save', {
    name: trimmedName,
    description: description.value.trim() ? description.value.trim() : null,
    is_public: isPublic.value,
  })
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="catalog ? 'Edit catalog' : 'Create new catalog'"
    @close="emit('close')"
  >
    <form class="flex flex-col gap-gutter-md" @submit.prevent="handleSubmit">
      <p
        v-if="errorMsg"
        class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-body text-body-sm text-on-error-container"
      >
        {{ errorMsg }}
      </p>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Catalog title *</span>
        <input
          v-model="name"
          type="text"
          required
          maxlength="100"
          placeholder="e.g. Distributed Systems Lectures"
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Description</span>
        <textarea
          v-model="description"
          rows="3"
          placeholder="Concise summary of the videos in this catalog..."
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="inline-flex items-center gap-gutter-sm cursor-pointer">
        <input
          v-model="isPublic"
          type="checkbox"
          class="w-4 h-4 accent-dusk-blue border border-outline-variant rounded-sm"
        />
        <span class="font-label text-label-sm text-on-surface">
          Make catalog public (visible to guests and members)
        </span>
      </label>

      <div class="flex justify-end gap-gutter-sm pt-gutter-sm border-t border-outline-variant">
        <button
          type="button"
          :disabled="loading"
          class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
          @click="emit('close')"
        >
          Cancel
        </button>
        <button
          type="submit"
          :disabled="loading"
          class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer disabled:opacity-60"
        >
          <LoadingSpinner v-if="loading" inline light />
          <span>{{ catalog ? 'Save changes' : 'Create catalog' }}</span>
        </button>
      </div>
    </form>
  </BaseModal>
</template>
