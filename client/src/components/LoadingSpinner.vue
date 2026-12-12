<script setup lang="ts">
withDefaults(
  defineProps<{
    label?: string
    light?: boolean
    inline?: boolean
  }>(),
  {
    label: '',
    light: false,
    inline: false,
  },
)
</script>

<template>
  <span
    :class="[
      'inline-flex items-center gap-gutter-sm',
      inline ? '' : 'py-gutter-md justify-center',
    ]"
    role="status"
    aria-live="polite"
  >
    <span :class="light ? 'cn-spinner-light' : 'cn-spinner'" aria-hidden="true" />
    <span v-if="label" class="font-label text-label-sm">{{ label }}</span>
  </span>
</template>
