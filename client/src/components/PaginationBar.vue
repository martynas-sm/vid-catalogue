<script setup lang="ts">
const props = defineProps<{
  offset: number
  limit: number
  total: number
}>()

const emit = defineEmits<{
  change: [newOffset: number]
}>()
</script>

<template>
  <div
    v-if="total > limit"
    class="flex items-center justify-between pt-gutter-sm border-t border-outline-variant"
  >
    <button
      type="button"
      :disabled="offset === 0"
      class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer disabled:opacity-40"
      @click="emit('change', Math.max(0, props.offset - props.limit))"
    >
      Previous
    </button>
    <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
      Page {{ Math.floor(offset / limit) + 1 }} of {{ Math.ceil(total / limit) }}
    </span>
    <button
      type="button"
      :disabled="offset + limit >= total"
      class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer disabled:opacity-40"
      @click="emit('change', props.offset + props.limit)"
    >
      Next
    </button>
  </div>
</template>
