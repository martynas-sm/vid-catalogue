<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'

const emit = defineEmits<{
  openSecurity: []
}>()

const route = useRoute()
const router = useRouter()
const { user, isAuthenticated, isAdmin, canCreateCatalog, logout } = useAuth()
const { showToast } = useToast()

const mobileOpen = ref(false)
const loggingOut = ref(false)

watch(
  () => route.fullPath,
  () => {
    mobileOpen.value = false
  },
)

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

async function handleLogout() {
  loggingOut.value = true
  try {
    await logout()
    showToast('Signed out successfully.', 'info')
    if (route.meta.requiresAuth || route.meta.requiresAdmin || route.meta.requiresCreator) {
      await router.push('/')
    }
  } finally {
    loggingOut.value = false
    mobileOpen.value = false
  }
}
</script>

<template>
  <header class="cn-header-bar">
    <div class="cn-page-container max-w-6xl mx-auto px-page-margin h-14 flex items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-lg min-w-0">
        <RouterLink to="/" class="flex items-center gap-gutter-sm text-on-primary shrink-0">
          <span class="material-symbols-outlined text-headline-md" aria-hidden="true">
            video_library
          </span>
          <span class="font-headline text-headline-md">ClipNote</span>
        </RouterLink>

        <nav aria-label="Main navigation" class="cn-desktop-nav items-center gap-gutter-sm">
          <RouterLink
            to="/"
            :class="[
              'inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm',
              isActive('/')
                ? 'bg-blue-slate text-on-secondary'
                : 'text-primary-container hover:text-on-primary',
            ]"
          >
            <span class="material-symbols-outlined text-body-md" aria-hidden="true">public</span>
            <span>Public catalogs</span>
          </RouterLink>

          <RouterLink
            v-if="canCreateCatalog"
            to="/catalogs"
            :class="[
              'inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm',
              isActive('/catalogs')
                ? 'bg-blue-slate text-on-secondary'
                : 'text-primary-container hover:text-on-primary',
            ]"
          >
            <span class="material-symbols-outlined text-body-md" aria-hidden="true">folder</span>
            <span>My catalogs</span>
          </RouterLink>

          <RouterLink
            v-if="isAdmin"
            to="/admin"
            :class="[
              'inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm',
              isActive('/admin')
                ? 'bg-blue-slate text-on-secondary'
                : 'text-primary-container hover:text-on-primary',
            ]"
          >
            <span class="material-symbols-outlined text-body-md" aria-hidden="true">
              admin_panel_settings
            </span>
            <span>Admin</span>
          </RouterLink>
        </nav>
      </div>

      <!-- Desktop right controls -->
      <div class="cn-desktop-nav items-center gap-gutter-sm shrink-0">
        <template v-if="isAuthenticated && user">
          <span class="font-mono text-mono-sm text-primary-container">
            @{{ user.username }} ({{ user.role }})
          </span>
          <button
            type="button"
            class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-blue-slate text-on-secondary border border-outline rounded-sm font-label text-label-sm hover:bg-surface-container-lowest hover:text-on-surface cursor-pointer"
            @click="emit('openSecurity')"
          >
            <span class="material-symbols-outlined text-body-md" aria-hidden="true">security</span>
            <span>Security / 2FA</span>
          </button>
          <button
            type="button"
            :disabled="loggingOut"
            class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer disabled:opacity-60"
            @click="handleLogout"
          >
            <span class="material-symbols-outlined text-body-md" aria-hidden="true">logout</span>
            <span>Log out</span>
          </button>
        </template>
        <template v-else>
          <RouterLink
            to="/?auth=login#auth-panel"
            class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container"
          >
            Sign in
          </RouterLink>
          <RouterLink
            to="/?auth=register#auth-panel"
            class="px-gutter-md py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary"
          >
            Register
          </RouterLink>
        </template>
      </div>

      <!-- Mobile hamburger toggle -->
      <button
        type="button"
        class="cn-mobile-toggle items-center justify-center p-gutter-xs bg-blue-slate text-on-secondary border border-outline rounded-sm cursor-pointer"
        aria-label="Toggle navigation menu"
        :aria-expanded="mobileOpen"
        @click="mobileOpen = !mobileOpen"
      >
        <span class="material-symbols-outlined text-headline-md" aria-hidden="true">
          {{ mobileOpen ? 'close' : 'menu' }}
        </span>
      </button>
    </div>

    <!-- Mobile drawer <= 768px -->
    <div
      :class="[
        'cn-mobile-drawer flex-col gap-gutter-sm px-gutter-md py-gutter-md bg-blue-slate border-t border-outline',
        mobileOpen ? 'is-open' : '',
      ]"
    >
      <RouterLink
        to="/"
        class="inline-flex items-center gap-gutter-sm px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm text-on-primary hover:bg-dusk-blue"
      >
        <span class="material-symbols-outlined text-body-md" aria-hidden="true">public</span>
        <span>Public catalogs</span>
      </RouterLink>

      <RouterLink
        v-if="canCreateCatalog"
        to="/catalogs"
        class="inline-flex items-center gap-gutter-sm px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm text-on-primary hover:bg-dusk-blue"
      >
        <span class="material-symbols-outlined text-body-md" aria-hidden="true">folder</span>
        <span>My catalogs</span>
      </RouterLink>

      <RouterLink
        v-if="isAdmin"
        to="/admin"
        class="inline-flex items-center gap-gutter-sm px-gutter-sm py-gutter-xs rounded-sm font-label text-label-sm text-on-primary hover:bg-dusk-blue"
      >
        <span class="material-symbols-outlined text-body-md" aria-hidden="true">
          admin_panel_settings
        </span>
        <span>Admin</span>
      </RouterLink>

      <div class="pt-gutter-sm border-t border-outline flex flex-wrap items-center justify-between gap-gutter-sm">
        <template v-if="isAuthenticated && user">
          <span class="font-mono text-mono-sm text-primary-container">
            @{{ user.username }} ({{ user.role }})
          </span>
          <div class="flex items-center gap-gutter-sm">
            <button
              type="button"
              class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-dusk-blue text-on-primary border border-outline rounded-sm font-label text-label-sm cursor-pointer"
              @click="
                () => {
                  mobileOpen = false
                  emit('openSecurity')
                }
              "
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">security</span>
              <span>Security / 2FA</span>
            </button>
            <button
              type="button"
              :disabled="loggingOut"
              class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm cursor-pointer"
              @click="handleLogout"
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">logout</span>
              <span>Log out</span>
            </button>
          </div>
        </template>
        <template v-else>
          <RouterLink
            to="/#auth-panel"
            class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm"
          >
            Sign in / Register
          </RouterLink>
        </template>
      </div>
    </div>
  </header>
</template>
