<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import type { Video, VideoPayload } from '@/types/api'
import { isSafeHttpUrl } from '@/utils/youtube'

const props = withDefaults(
  defineProps<{
    open: boolean
    video?: Video | null
    loading?: boolean
  }>(),
  {
    video: null,
    loading: false,
  },
)

const emit = defineEmits<{
  close: []
  save: [payload: VideoPayload]
}>()

const title = ref('')
const url = ref('')
const duration = ref<number>(0)
const description = ref('')
const errorMsg = ref('')

watch(
  () => [props.open, props.video] as const,
  ([isOpen, vid]) => {
    if (isOpen) {
      title.value = vid?.title ?? ''
      url.value = vid?.url ?? ''
      duration.value = vid?.duration ?? 0
      description.value = vid?.description ?? ''
      errorMsg.value = ''
    }
  },
  { immediate: true },
)

function handleSubmit() {
  const trimmedTitle = title.value.trim()
  const trimmedUrl = url.value.trim()
  if (!trimmedTitle) {
    errorMsg.value = 'Video title is required.'
    return
  }
  if (!trimmedUrl || !isSafeHttpUrl(trimmedUrl)) {
    errorMsg.value = 'Enter a valid http:// or https:// video URL.'
    return
  }
  const numericDuration = Number(duration.value)
  if (!Number.isFinite(numericDuration) || numericDuration < 0) {
    errorMsg.value = 'Duration must be a non-negative number of seconds.'
    return
  }

  errorMsg.value = ''
  emit('save', {
    title: trimmedTitle,
    url: trimmedUrl,
    duration: numericDuration,
    description: description.value.trim() ? description.value.trim() : null,
  })
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="video ? 'Edit video' : 'Add video to catalog'"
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
        <span class="font-label text-label-sm text-on-surface">Video title *</span>
        <input
          v-model="title"
          type="text"
          required
          minlength="1"
          maxlength="255"
          placeholder="e.g. Lecture 6: Raft Consensus"
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">YouTube URL *</span>
        <input
          v-model="url"
          type="url"
          required
          maxlength="500"
          placeholder="https://www.youtube.com/watch?v=..."
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Duration (seconds)</span>
        <input
          v-model.number="duration"
          type="number"
          min="0"
          step="1"
          placeholder="600"
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Description</span>
        <textarea
          v-model="description"
          rows="3"
          placeholder="Optional description for this video..."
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
          <span>{{ video ? 'Save video' : 'Add video' }}</span>
        </button>
      </div>
    </form>
  </BaseModal>
</template>
