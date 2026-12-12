<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { catalogsApi } from '@/api/endpoints'
import CatalogFormModal from '@/components/CatalogFormModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import type { Catalog, CatalogPayload } from '@/types/api'

const emit = defineEmits<{
  openSecurity: []
}>()

const route = useRoute()
const router = useRouter()
const { user, isAuthenticated, isAdmin, canCreateCatalog, login, register } = useAuth()
const { showToast } = useToast()

const authTab = ref<'login' | 'register'>(
  route.query.auth === 'register' ? 'register' : 'login',
)

watch(
  () => route.query.auth,
  (mode) => {
    if (mode === 'register' || mode === 'login') {
      authTab.value = mode
    }
  },
)
const loginUsername = ref('')
const loginPassword = ref('')
const loginTotp = ref('')
const authSubmitting = ref(false)
const authError = ref('')

const regUsername = ref('')
const regEmail = ref('')
const regPassword = ref('')

const catalogs = ref<Catalog[]>([])
const total = ref(0)
const limit = 9
const offset = ref(0)
const searchQuery = ref('')
const loadingCatalogs = ref(false)
const catalogsError = ref('')

const createModalOpen = ref(false)
const creatingCatalog = ref(false)

async function loadCatalogs() {
  loadingCatalogs.value = true
  catalogsError.value = ''
  try {
    const res = await catalogsApi.list({
      limit,
      offset: offset.value,
      name: searchQuery.value.trim() || undefined,
    })
    catalogs.value = res.catalogs
    total.value = res.pagination.total
  } catch (err) {
    catalogsError.value =
      err instanceof ApiError ? err.detail : 'Failed to load catalogs.'
  } finally {
    loadingCatalogs.value = false
  }
}

async function handleLogin() {
  authError.value = ''
  authSubmitting.value = true
  try {
    const loggedInUser = await login({
      username: loginUsername.value,
      password: loginPassword.value,
      totp_code: loginTotp.value.trim() ? loginTotp.value.trim() : undefined,
    })
    loginPassword.value = ''
    loginTotp.value = ''
    showToast(`Welcome back, @${loggedInUser.username}!`, 'success')
  } catch (err) {
    authError.value = err instanceof ApiError ? err.detail : 'Sign in failed.'
  } finally {
    authSubmitting.value = false
  }
}

async function handleRegister() {
  authError.value = ''
  authSubmitting.value = true
  try {
    await register({
      username: regUsername.value,
      email: regEmail.value,
      password: regPassword.value,
    })
    const createdUsername = regUsername.value.trim()
    regPassword.value = ''
    authTab.value = 'login'
    loginUsername.value = createdUsername
    showToast('Account created! You can now sign in.', 'success')
  } catch (err) {
    authError.value = err instanceof ApiError ? err.detail : 'Registration failed.'
  } finally {
    authSubmitting.value = false
  }
}

async function handleCreateCatalog(payload: CatalogPayload) {
  creatingCatalog.value = true
  try {
    const created = await catalogsApi.create(payload)
    createModalOpen.value = false
    showToast(`Catalog "${created.name}" created.`, 'success')
    await router.push(`/catalogs/${created.id}`)
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to create catalog.', 'error')
  } finally {
    creatingCatalog.value = false
  }
}

function handleSearch() {
  offset.value = 0
  void loadCatalogs()
}

function handlePageChange(newOffset: number) {
  offset.value = newOffset
  void loadCatalogs()
}

watch(
  () => user.value?.id ?? null,
  () => {
    offset.value = 0
    void loadCatalogs()
  },
)

onMounted(() => {
  void loadCatalogs()
})
</script>

<template>
  <div class="flex flex-col gap-gutter-lg">
    <!-- Overview & Auth Split -->
    <section class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
      <!-- Intro Panel -->
      <div
        id="how-it-works"
        class="lg:col-span-7 bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
      >
        <h1 class="font-headline text-headline-lg text-on-surface text-balance">
          Re-watch YouTube videos and search transcripts without scrubbing.
        </h1>
        <p class="font-body text-body-md text-on-surface-variant text-pretty">
          ClipNote organizes YouTube lectures, tutorials, and talks into focused catalogs. Save
          timestamped annotations, read full transcripts, and run semantic searches across every
          note and spoken line in a catalog.
        </p>
        <img
          src="/clipnote-workflow.svg"
          alt="ClipNote workflow: organize YouTube videos, annotate transcripts, and run semantic search"
          class="w-full max-w-full h-auto border border-outline-variant rounded-sm bg-surface-container-low"
        />
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md pt-gutter-sm border-t border-outline-variant">
          <div class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-primary">1. Catalog videos</span>
            <p class="font-body text-body-sm text-on-surface-variant">
              Group YouTube links into public or private topic folders.
            </p>
          </div>
          <div class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-primary">2. Annotate intervals</span>
            <p class="font-body text-body-sm text-on-surface-variant">
              Attach notes to exact start and end timestamps.
            </p>
          </div>
          <div class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-primary">3. Semantic search</span>
            <p class="font-body text-body-sm text-on-surface-variant">
              Find concepts across transcripts and notes by meaning.
            </p>
          </div>
        </div>
      </div>

      <!-- Auth Card or Authenticated Account Summary -->
      <aside
        id="auth-panel"
        class="lg:col-span-5 bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
      >
        <template v-if="isAuthenticated && user">
          <div class="flex items-start justify-between gap-gutter-sm border-b border-outline-variant pb-gutter-sm">
            <div>
              <h2 class="font-headline text-headline-md text-on-surface">
                Signed in as @{{ user.username }}
              </h2>
              <p class="font-body text-body-sm text-on-surface-variant">
                {{ user.email }} · Role: <span class="font-mono text-mono-sm">{{ user.role }}</span>
              </p>
            </div>
            <span class="px-gutter-sm py-gutter-xs bg-primary-container border border-primary rounded-sm font-label text-label-sm text-on-primary-container">
              Active
            </span>
          </div>

          <p class="font-body text-body-sm text-on-surface-variant">
            <template v-if="canCreateCatalog">
              Open a catalog below, create a new catalog, or manage your collections in My catalogs.
            </template>
            <template v-else>
              Open any public catalog below to watch videos, inspect transcripts, and add your own timestamped annotations.
            </template>
          </p>

          <div class="flex flex-wrap gap-gutter-sm">
            <RouterLink
              v-if="canCreateCatalog"
              to="/catalogs"
              class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary"
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">folder</span>
              <span>My catalogs</span>
            </RouterLink>
            <button
              v-if="canCreateCatalog"
              type="button"
              class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-surface-container-lowest text-primary border border-primary rounded-sm font-label text-label-sm hover:bg-primary-container cursor-pointer"
              @click="createModalOpen = true"
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">add</span>
              <span>Create catalog</span>
            </button>
            <RouterLink
              v-if="isAdmin"
              to="/admin"
              class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-secondary text-on-secondary border border-secondary rounded-sm font-label text-label-sm hover:bg-primary"
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">
                admin_panel_settings
              </span>
              <span>Admin panel</span>
            </RouterLink>
            <button
              type="button"
              class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
              @click="emit('openSecurity')"
            >
              <span class="material-symbols-outlined text-body-md" aria-hidden="true">security</span>
              <span>Security / 2FA</span>
            </button>
          </div>
        </template>

        <template v-else>
          <div class="flex border-b border-outline-variant">
            <button
              type="button"
              :class="[
                'px-gutter-md py-gutter-sm border-b-2 font-label text-label-lg cursor-pointer',
                authTab === 'login'
                  ? 'border-primary text-primary'
                  : 'border-transparent text-on-surface-variant hover:text-on-surface',
              ]"
              @click="
                () => {
                  authTab = 'login'
                  authError = ''
                }
              "
            >
              Sign in
            </button>
            <button
              type="button"
              :class="[
                'px-gutter-md py-gutter-sm border-b-2 font-label text-label-lg cursor-pointer',
                authTab === 'register'
                  ? 'border-primary text-primary'
                  : 'border-transparent text-on-surface-variant hover:text-on-surface',
              ]"
              @click="
                () => {
                  authTab = 'register'
                  authError = ''
                }
              "
            >
              Register
            </button>
          </div>

          <p
            v-if="authError"
            class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-body text-body-sm text-on-error-container"
          >
            {{ authError }}
          </p>

          <!-- Login Form -->
          <form
            v-if="authTab === 'login'"
            class="flex flex-col gap-gutter-md"
            @submit.prevent="handleLogin"
          >
            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Username *</span>
              <input
                v-model="loginUsername"
                type="text"
                required
                autocomplete="username"
                placeholder="e.g. adomas"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Password *</span>
              <input
                v-model="loginPassword"
                type="password"
                required
                autocomplete="current-password"
                placeholder="Enter your password"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">
                2FA Code <span class="text-on-surface-variant font-normal">(optional, if enabled)</span>
              </span>
              <input
                v-model="loginTotp"
                type="text"
                inputmode="numeric"
                maxlength="6"
                placeholder="6-digit TOTP code"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <button
              type="submit"
              :disabled="authSubmitting"
              class="w-full inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
            >
              <LoadingSpinner v-if="authSubmitting" inline light />
              <span>Sign in to ClipNote</span>
            </button>
          </form>

          <!-- Register Form -->
          <form
            v-else
            class="flex flex-col gap-gutter-md"
            @submit.prevent="handleRegister"
          >
            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Username *</span>
              <input
                v-model="regUsername"
                type="text"
                required
                minlength="3"
                maxlength="50"
                placeholder="e.g. tomas_k"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Email address *</span>
              <input
                v-model="regEmail"
                type="email"
                required
                placeholder="you@example.com"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <label class="flex flex-col gap-gutter-xs">
              <span class="font-label text-label-sm text-on-surface">Password *</span>
              <input
                v-model="regPassword"
                type="password"
                required
                minlength="8"
                maxlength="128"
                placeholder="Minimum 8 characters"
                class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </label>

            <button
              type="submit"
              :disabled="authSubmitting"
              class="w-full inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
            >
              <LoadingSpinner v-if="authSubmitting" inline light />
              <span>Create account</span>
            </button>
          </form>
        </template>
      </aside>
    </section>

    <!-- Public Catalogs Directory -->
    <section id="catalogs" class="flex flex-col gap-gutter-md">
      <div class="flex flex-wrap items-end justify-between gap-gutter-md border-b border-outline-variant pb-gutter-sm">
        <div>
          <h2 class="font-headline text-headline-md text-on-surface">
            {{ isAuthenticated ? 'Available catalogs' : 'Public catalogs' }}
          </h2>
          <p class="font-body text-body-sm text-on-surface-variant">
            Browse shared video collections, inspect transcripts, and run semantic searches.
          </p>
        </div>

        <form class="flex items-center gap-gutter-sm w-full sm:w-auto" @submit.prevent="handleSearch">
          <input
            v-model="searchQuery"
            type="search"
            placeholder="Filter catalogs by name..."
            class="flex-1 sm:w-56 px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
          />
          <button
            type="submit"
            class="px-gutter-md py-gutter-xs bg-secondary text-on-secondary border border-secondary rounded-sm font-label text-label-sm hover:bg-primary cursor-pointer"
          >
            Filter
          </button>
        </form>
      </div>

      <div class="flex items-center justify-between">
        <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
          Showing {{ catalogs.length }} of {{ total }} catalogs
        </span>
      </div>

      <!-- Loading Skeletons -->
      <div v-if="loadingCatalogs" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-md">
        <div
          v-for="idx in 3"
          :key="idx"
          class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm"
        >
          <div class="h-5 w-2/3 rounded-sm cn-skeleton" />
          <div class="h-4 w-full rounded-sm cn-skeleton" />
          <div class="h-4 w-1/2 rounded-sm cn-skeleton" />
        </div>
      </div>

      <!-- Error State -->
      <div
        v-else-if="catalogsError"
        class="bg-error-container border border-error rounded-md p-gutter-md flex items-center justify-between gap-gutter-md"
      >
        <p class="font-body text-body-sm text-on-error-container">{{ catalogsError }}</p>
        <button
          type="button"
          class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm cursor-pointer"
          @click="loadCatalogs"
        >
          Retry
        </button>
      </div>

      <!-- Empty State -->
      <div
        v-else-if="catalogs.length === 0"
        class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-lg text-center"
      >
        <p class="font-body text-body-md text-on-surface-variant">
          No catalogs matched your filter.
        </p>
      </div>

      <!-- Catalog Cards -->
      <div
        v-else
        class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-md items-stretch"
      >
        <RouterLink
          v-for="catalog in catalogs"
          :key="catalog.id"
          :to="`/catalogs/${catalog.id}`"
          class="h-full bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-gutter-sm hover:border-primary hover:bg-surface-container-low"
        >
          <div class="flex flex-col gap-gutter-xs">
            <header class="flex items-start justify-between gap-gutter-sm">
              <h3 class="font-title text-title-md text-primary">{{ catalog.name }}</h3>
              <span
                :class="[
                  'shrink-0 px-gutter-sm py-gutter-xs border rounded-sm font-label text-label-sm',
                  catalog.is_public
                    ? 'bg-surface-container border-outline-variant text-on-surface-variant'
                    : 'bg-rose-tint border-old-rose text-on-rose-tint',
                ]"
              >
                {{ catalog.is_public ? 'Public' : 'Private' }}
              </span>
            </header>
            <p class="font-body text-body-sm text-on-surface-variant">
              {{ catalog.description || 'No description provided.' }}
            </p>
          </div>
          <p class="font-mono text-mono-sm text-on-surface-variant tabular-nums pt-gutter-sm border-t border-outline-variant">
            @{{ catalog.owner_username || 'user' }} · {{ catalog.video_count ?? 0 }} videos ·
            {{ catalog.annotation_count ?? 0 }} notes
          </p>
        </RouterLink>
      </div>

      <PaginationBar :offset="offset" :limit="limit" :total="total" @change="handlePageChange" />
    </section>

    <CatalogFormModal
      :open="createModalOpen"
      :loading="creatingCatalog"
      @close="createModalOpen = false"
      @save="handleCreateCatalog"
    />
  </div>
</template>
