<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    videoTitle: string
    initialRawText: string
    saving?: boolean
    fetching?: boolean
  }>(),
  {
    saving: false,
    fetching: false,
  },
)

const emit = defineEmits<{
  close: []
  save: [rawText: string]
  fetchYouTube: []
  clear: []
}>()

const rawText = ref('')

watch(
  () => [props.open, props.initialRawText] as const,
  ([isOpen, text]) => {
    if (isOpen) {
      rawText.value = text
    }
  },
  { immediate: true },
)

function handleSave() {
  emit('save', rawText.value)
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="`Edit transcript — ${videoTitle}`"
    max-width-class="max-w-2xl"
    @close="emit('close')"
  >
    <div class="flex flex-col gap-gutter-md">
      <div class="flex flex-wrap items-center justify-between gap-gutter-sm bg-surface-container-low border border-outline-variant rounded-sm p-gutter-sm">
        <p class="font-body text-body-sm text-on-surface-variant">
          Format lines with timestamps like <code class="font-mono text-mono-sm">[01:25] Spoken text</code> or paste plain text.
        </p>
        <button
          type="button"
          :disabled="fetching || saving"
          class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-surface-container-lowest text-primary border border-primary rounded-sm font-label text-label-sm hover:bg-primary-container cursor-pointer disabled:opacity-60"
          @click="emit('fetchYouTube')"
        >
          <LoadingSpinner v-if="fetching" inline />
          <span v-else class="material-symbols-outlined text-body-md" aria-hidden="true">
            subtitles
          </span>
          <span>Auto-fetch YouTube captions</span>
        </button>
      </div>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Transcript text</span>
        <textarea
          v-model="rawText"
          rows="10"
          placeholder="[00:15] Welcome to this lecture on distributed consensus..."
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
        />
      </label>

      <div class="flex flex-wrap items-center justify-between gap-gutter-sm pt-gutter-sm border-t border-outline-variant">
        <button
          type="button"
          :disabled="saving || fetching"
          class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer disabled:opacity-60"
          @click="emit('clear')"
        >
          Clear transcript
        </button>

        <div class="flex items-center gap-gutter-sm">
          <button
            type="button"
            :disabled="saving || fetching"
            class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
            @click="emit('close')"
          >
            Cancel
          </button>
          <button
            type="button"
            :disabled="saving || fetching"
            class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer disabled:opacity-60"
            @click="handleSave"
          >
            <LoadingSpinner v-if="saving" inline light />
            <span>Save &amp; index transcript</span>
          </button>
        </div>
      </div>
    </div>
  </BaseModal>
</template>
