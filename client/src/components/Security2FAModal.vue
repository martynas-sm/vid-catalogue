<script setup lang="ts">
import { ref, watch } from 'vue'
import QRCode from 'qrcode'
import { ApiError } from '@/api/client'
import BaseModal from '@/components/BaseModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import type { TOTPSetupResponse } from '@/types/api'

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
}>()

const { user, refreshSession, setup2FA, verify2FA } = useAuth()
const { showToast } = useToast()

const setupData = ref<TOTPSetupResponse | null>(null)
const qrDataUrl = ref<string | null>(null)
const totpCode = ref('')
const settingUp = ref(false)
const verifying = ref(false)
const refreshing = ref(false)
const errorMsg = ref('')

watch(
  () => [props.open, user.value?.id] as const,
  ([isOpen], prev) => {
    const prevUserId = prev?.[1]
    const currentUserId = user.value?.id
    if (!isOpen || (prev !== undefined && prevUserId !== currentUserId)) {
      setupData.value = null
      qrDataUrl.value = null
      totpCode.value = ''
      errorMsg.value = ''
    } else if (isOpen) {
      errorMsg.value = ''
      totpCode.value = ''
    }
  },
)

async function handleRefreshSession() {
  refreshing.value = true
  errorMsg.value = ''
  try {
    const ok = await refreshSession()
    if (ok) {
      showToast('Access token refreshed via POST /auth/refresh.', 'success')
    } else {
      showToast('Refresh token expired or invalid. Please sign in again.', 'error')
      emit('close')
    }
  } finally {
    refreshing.value = false
  }
}

async function handleSetup2FA() {
  settingUp.value = true
  errorMsg.value = ''
  try {
    const data = await setup2FA()
    setupData.value = data
    qrDataUrl.value = await QRCode.toDataURL(data.otpauth_uri, {
      width: 192,
      margin: 1,
      color: {
        dark: '#161D1B',
        light: '#FFFFFF',
      },
    })
    showToast('2FA secret generated. Scan QR code and enter the 6-digit code.', 'info')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.detail : 'Could not initiate 2FA setup.'
  } finally {
    settingUp.value = false
  }
}

async function handleVerify2FA() {
  const cleanCode = totpCode.value.trim()
  if (cleanCode.length !== 6) {
    errorMsg.value = 'Enter the 6-digit authenticator code.'
    return
  }
  verifying.value = true
  errorMsg.value = ''
  try {
    await verify2FA(cleanCode)
    setupData.value = null
    qrDataUrl.value = null
    totpCode.value = ''
    showToast('Two-factor authentication is now enabled.', 'success')
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.detail : 'Verification failed.'
  } finally {
    verifying.value = false
  }
}
</script>

<template>
  <BaseModal :open="open" title="Account Security &amp; 2FA" @close="emit('close')">
    <div class="flex flex-col gap-gutter-md">
      <div
        v-if="user"
        class="p-gutter-sm bg-surface-container-low border border-outline-variant rounded-sm flex flex-wrap items-center justify-between gap-gutter-sm"
      >
        <div class="flex flex-col gap-gutter-xs">
          <span class="font-title text-title-md text-on-surface">@{{ user.username }}</span>
          <span class="font-body text-body-sm text-on-surface-variant">
            {{ user.email }} · Role: <strong class="font-mono text-mono-sm">{{ user.role }}</strong>
          </span>
        </div>
        <span
          :class="[
            'px-gutter-sm py-gutter-xs border rounded-sm font-label text-label-sm',
            user.is_totp_enabled
              ? 'bg-primary-container border-primary text-on-primary-container'
              : 'bg-rose-tint border-old-rose text-on-rose-tint',
          ]"
        >
          {{ user.is_totp_enabled ? '2FA Enabled' : '2FA Disabled' }}
        </span>
      </div>

      <p
        v-if="errorMsg"
        class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-body text-body-sm text-on-error-container"
      >
        {{ errorMsg }}
      </p>

      <!-- Explicit Session Refresh section -->
      <div class="p-gutter-sm bg-surface-container-lowest border border-outline-variant rounded-sm flex flex-wrap items-center justify-between gap-gutter-sm">
        <div>
          <h3 class="font-label text-label-lg text-on-surface">JWT Access Session</h3>
          <p class="font-body text-body-sm text-on-surface-variant">
            Exchange your active refresh token for a fresh short-lived access JWT.
          </p>
        </div>
        <button
          type="button"
          :disabled="refreshing"
          class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-secondary text-on-secondary border border-secondary rounded-sm font-label text-label-sm hover:bg-primary cursor-pointer disabled:opacity-60"
          @click="handleRefreshSession"
        >
          <LoadingSpinner v-if="refreshing" inline light />
          <span v-else class="material-symbols-outlined text-body-md" aria-hidden="true">
            refresh
          </span>
          <span>Refresh session</span>
        </button>
      </div>

      <!-- 2FA Setup section -->
      <div class="p-gutter-sm bg-surface-container-lowest border border-outline-variant rounded-sm flex flex-col gap-gutter-sm">
        <div class="flex flex-wrap items-center justify-between gap-gutter-sm">
          <div>
            <h3 class="font-label text-label-lg text-on-surface">Authenticator App (TOTP)</h3>
            <p class="font-body text-body-sm text-on-surface-variant">
              Protect sign-in with a 6-digit verification code.
            </p>
          </div>
          <button
            type="button"
            :disabled="settingUp"
            class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer disabled:opacity-60"
            @click="handleSetup2FA"
          >
            <LoadingSpinner v-if="settingUp" inline light />
            <span>{{ user?.is_totp_enabled ? 'Reconfigure 2FA' : 'Setup 2FA QR' }}</span>
          </button>
        </div>

        <div
          v-if="setupData"
          class="pt-gutter-sm border-t border-outline-variant flex flex-col sm:flex-row gap-gutter-md items-start"
        >
          <div
            v-if="qrDataUrl"
            class="p-gutter-xs bg-surface-container-lowest border border-outline-variant rounded-sm shrink-0"
          >
            <img :src="qrDataUrl" alt="TOTP 2FA QR Code" class="w-40 h-40" />
          </div>

          <form class="flex-1 flex flex-col gap-gutter-sm w-full" @submit.prevent="handleVerify2FA">
            <div class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Manual secret key</span>
              <code class="px-gutter-sm py-gutter-xs bg-surface-container-low border border-outline-variant rounded-sm font-mono text-mono-sm break-all">
                {{ setupData.secret }}
              </code>
            </div>

            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">6-digit verification code</span>
              <input
                v-model="totpCode"
                type="text"
                inputmode="numeric"
                maxlength="6"
                minlength="6"
                required
                placeholder="123456"
                class="w-full px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
              />
            </label>

            <button
              type="submit"
              :disabled="verifying"
              class="inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer disabled:opacity-60"
            >
              <LoadingSpinner v-if="verifying" inline light />
              <span>Verify &amp; enable 2FA</span>
            </button>
          </form>
        </div>
      </div>
    </div>

    <template #footer>
      <button
        type="button"
        class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
        @click="emit('close')"
      >
        Close
      </button>
    </template>
  </BaseModal>
</template>
