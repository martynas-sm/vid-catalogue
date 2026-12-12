<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import type { Annotation, AnnotationPayload } from '@/types/api'
import { formatTimestamp, parseTimestamp } from '@/utils/youtube'

const props = withDefaults(
  defineProps<{
    open: boolean
    annotation: Annotation | null
    loading?: boolean
  }>(),
  {
    loading: false,
  },
)

const emit = defineEmits<{
  close: []
  save: [payload: AnnotationPayload]
}>()

const fromText = ref('00:00')
const toText = ref('00:10')
const noteText = ref('')
const errorMsg = ref('')

watch(
  () => [props.open, props.annotation] as const,
  ([isOpen, ann]) => {
    if (isOpen && ann) {
      fromText.value = formatTimestamp(ann.from_dur)
      toText.value = formatTimestamp(ann.to_dur)
      noteText.value = ann.text
      errorMsg.value = ''
    }
  },
  { immediate: true },
)

function handleSubmit() {
  const fromSec = parseTimestamp(fromText.value)
  const toSec = parseTimestamp(toText.value)
  if (fromSec === null || toSec === null) {
    errorMsg.value = 'Use MM:SS, HH:MM:SS, or seconds for start and end times.'
    return
  }
  if (fromSec > toSec) {
    errorMsg.value = 'Start time cannot be greater than end time.'
    return
  }
  const trimmedNote = noteText.value.trim()
  if (!trimmedNote) {
    errorMsg.value = 'Annotation text is required.'
    return
  }

  errorMsg.value = ''
  emit('save', {
    from_dur: fromSec,
    to_dur: toSec,
    text: trimmedNote,
  })
}
</script>

<template>
  <BaseModal :open="open" title="Edit annotation" @close="emit('close')">
    <form class="flex flex-col gap-gutter-md" @submit.prevent="handleSubmit">
      <p
        v-if="errorMsg"
        class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-body text-body-sm text-on-error-container"
      >
        {{ errorMsg }}
      </p>

      <div class="grid grid-cols-2 gap-gutter-sm">
        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-sm text-on-surface">Start time (MM:SS)</span>
          <input
            v-model="fromText"
            type="text"
            required
            placeholder="04:12"
            class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
          />
        </label>
        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-sm text-on-surface">End time (MM:SS)</span>
          <input
            v-model="toText"
            type="text"
            required
            placeholder="05:30"
            class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
          />
        </label>
      </div>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Annotation note *</span>
        <textarea
          v-model="noteText"
          rows="3"
          required
          maxlength="1000"
          placeholder="Describe what happens in this segment..."
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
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
          <span>Save annotation</span>
        </button>
      </div>
    </form>
  </BaseModal>
</template>
