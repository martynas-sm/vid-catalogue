<script setup lang="ts">
import { ref, watch } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import type { User, UserRole, UserUpdatePayload } from '@/types/api'

const props = withDefaults(
  defineProps<{
    open: boolean
    user: User | null
    loading?: boolean
  }>(),
  {
    loading: false,
  },
)

const emit = defineEmits<{
  close: []
  save: [payload: UserUpdatePayload]
}>()

const username = ref('')
const email = ref('')
const role = ref<UserRole>('creator')
const errorMsg = ref('')

watch(
  () => [props.open, props.user] as const,
  ([isOpen, targetUser]) => {
    if (isOpen && targetUser) {
      username.value = targetUser.username
      email.value = targetUser.email
      role.value = targetUser.role
      errorMsg.value = ''
    }
  },
  { immediate: true },
)

function handleSubmit() {
  const cleanUser = username.value.trim()
  const cleanEmail = email.value.trim()
  if (cleanUser.length < 3) {
    errorMsg.value = 'Username must be at least 3 characters.'
    return
  }
  if (!cleanEmail) {
    errorMsg.value = 'Email is required.'
    return
  }
  errorMsg.value = ''
  emit('save', {
    username: cleanUser,
    email: cleanEmail,
    role: role.value,
  })
}
</script>

<template>
  <BaseModal :open="open" title="Edit user account" @close="emit('close')">
    <form class="flex flex-col gap-gutter-md" @submit.prevent="handleSubmit">
      <p
        v-if="errorMsg"
        class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-body text-body-sm text-on-error-container"
      >
        {{ errorMsg }}
      </p>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Username *</span>
        <input
          v-model="username"
          type="text"
          required
          minlength="3"
          maxlength="50"
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Email address *</span>
        <input
          v-model="email"
          type="email"
          required
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        />
      </label>

      <label class="flex flex-col gap-gutter-xs">
        <span class="font-label text-label-sm text-on-surface">Role *</span>
        <select
          v-model="role"
          class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
        >
          <option value="viewer">viewer (read + annotate)</option>
          <option value="creator">creator (own catalogs + videos + annotate)</option>
          <option value="admin">admin (full moderation)</option>
        </select>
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
          <span>Save user</span>
        </button>
      </div>
    </form>
  </BaseModal>
</template>
