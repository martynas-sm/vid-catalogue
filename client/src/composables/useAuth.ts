import { computed, ref } from 'vue'
import {
  clearStoredTokens,
  getStoredAccessToken,
  getStoredRefreshToken,
  refreshAccessTokenSingleFlight,
  registerSessionInvalidatedHandler,
  setStoredTokens,
} from '@/api/client'
import { authApi } from '@/api/endpoints'
import type { LoginPayload, RegisterPayload, TOTPSetupResponse, User } from '@/types/api'

const user = ref<User | null>(null)
const accessToken = ref<string | null>(getStoredAccessToken())
const refreshToken = ref<string | null>(getStoredRefreshToken())
const authReady = ref(false)
const authLoading = ref(false)

let initPromise: Promise<void> | null = null

registerSessionInvalidatedHandler(() => {
  user.value = null
  accessToken.value = null
  refreshToken.value = null
})

export function useAuth() {
  const isAuthenticated = computed(() => Boolean(user.value && accessToken.value))
  const isAdmin = computed(() => user.value?.role === 'admin')
  const canCreateCatalog = computed(
    () => user.value?.role === 'creator' || user.value?.role === 'admin',
  )

  const syncTokenRefs = () => {
    accessToken.value = getStoredAccessToken()
    refreshToken.value = getStoredRefreshToken()
  }

  const clearSessionState = () => {
    clearStoredTokens()
    user.value = null
    accessToken.value = null
    refreshToken.value = null
  }

  const initAuth = async (): Promise<void> => {
    if (initPromise) {
      return initPromise
    }

    initPromise = (async () => {
      syncTokenRefs()
      if (!accessToken.value && !refreshToken.value) {
        authReady.value = true
        return
      }

      authLoading.value = true
      try {
        if (!accessToken.value && refreshToken.value) {
          await refreshAccessTokenSingleFlight()
          syncTokenRefs()
        }
        if (getStoredAccessToken()) {
          user.value = await authApi.me()
          syncTokenRefs()
        }
      } catch {
        clearSessionState()
      } finally {
        authLoading.value = false
        authReady.value = true
      }
    })()

    return initPromise
  }

  const login = async (payload: LoginPayload): Promise<User> => {
    const cleanTotp = payload.totp_code?.trim()
    const tokens = await authApi.login({
      username: payload.username.trim(),
      password: payload.password,
      totp_code: cleanTotp ? cleanTotp : undefined,
    })

    setStoredTokens(tokens.access_token, tokens.refresh_token)
    syncTokenRefs()

    const me = await authApi.me()
    user.value = me
    authReady.value = true
    return me
  }

  const register = async (payload: RegisterPayload): Promise<User> => {
    return authApi.register({
      username: payload.username.trim(),
      email: payload.email.trim(),
      password: payload.password,
    })
  }

  const logout = async (): Promise<void> => {
    const currentRefresh = getStoredRefreshToken()
    try {
      if (getStoredAccessToken() || currentRefresh) {
        await authApi.logout(currentRefresh)
      }
    } catch {
      // Clear local session even if server revocation fails
    } finally {
      clearSessionState()
    }
  }

  const refreshSession = async (): Promise<boolean> => {
    const currentRefresh = getStoredRefreshToken()
    if (!currentRefresh) {
      clearSessionState()
      return false
    }
    const newToken = await refreshAccessTokenSingleFlight()
    syncTokenRefs()
    if (!newToken) {
      clearSessionState()
      return false
    }
    try {
      user.value = await authApi.me()
      return true
    } catch {
      clearSessionState()
      return false
    }
  }

  const setup2FA = async (): Promise<TOTPSetupResponse> => {
    return authApi.setup2FA()
  }

  const verify2FA = async (code: string): Promise<void> => {
    await authApi.verify2FA(code.trim())
    user.value = await authApi.me()
  }

  return {
    user,
    accessToken,
    refreshToken,
    authReady,
    authLoading,
    isAuthenticated,
    isAdmin,
    canCreateCatalog,
    initAuth,
    login,
    register,
    logout,
    refreshSession,
    setup2FA,
    verify2FA,
  }
}
