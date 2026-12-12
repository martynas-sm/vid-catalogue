<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ApiError } from '@/api/client'
import {
  adminApi,
  annotationsApi,
  catalogsApi,
  usersApi,
  videosApi,
} from '@/api/endpoints'
import AnnotationFormModal from '@/components/AnnotationFormModal.vue'
import CatalogFormModal from '@/components/CatalogFormModal.vue'
import ConfirmDeleteModal from '@/components/ConfirmDeleteModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import UserEditModal from '@/components/UserEditModal.vue'
import VideoFormModal from '@/components/VideoFormModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import type {
  AdminAnnotationItem,
  AdminVideoItem,
  AnnotationPayload,
  Catalog,
  CatalogPayload,
  User,
  UserUpdatePayload,
  VideoPayload,
} from '@/types/api'
import { formatTimestamp } from '@/utils/youtube'

type AdminTab = 'catalogs' | 'videos' | 'annotations' | 'users'

const { user: currentUser } = useAuth()
const { showToast } = useToast()

const activeTab = ref<AdminTab>('catalogs')
const searchQuery = ref('')
const limit = 10
const offset = ref(0)
const loading = ref(false)

const catalogs = ref<Catalog[]>([])
const catalogsTotal = ref(0)

const videos = ref<AdminVideoItem[]>([])
const videosTotal = ref(0)

const annotations = ref<AdminAnnotationItem[]>([])
const annotationsTotal = ref(0)

const users = ref<User[]>([])
const usersTotal = ref(0)

// Edit modals
const editingCatalog = ref<Catalog | null>(null)
const savingCatalog = ref(false)

const editingVideo = ref<AdminVideoItem | null>(null)
const savingVideo = ref(false)

const editingAnnotation = ref<AdminAnnotationItem | null>(null)
const savingAnnotation = ref(false)

const editingUser = ref<User | null>(null)
const savingUser = ref(false)

// Delete modal
const deleteTarget = ref<
  | { type: 'catalog'; item: Catalog }
  | { type: 'video'; item: AdminVideoItem }
  | { type: 'annotation'; item: AdminAnnotationItem }
  | { type: 'user'; item: User }
  | null
>(null)
const deleting = ref(false)

const tabs = computed(() => [
  { id: 'catalogs' as const, label: 'Catalogs', count: catalogsTotal.value },
  { id: 'videos' as const, label: 'Videos', count: videosTotal.value },
  { id: 'annotations' as const, label: 'Annotations', count: annotationsTotal.value },
  { id: 'users' as const, label: 'Users', count: usersTotal.value },
])

function currentTotal(): number {
  return tabs.value.find((t) => t.id === activeTab.value)?.count ?? 0
}

async function loadTab() {
  loading.value = true
  const q = searchQuery.value.trim() || undefined
  try {
    if (activeTab.value === 'catalogs') {
      const res = await catalogsApi.list({ limit, offset: offset.value, name: q })
      catalogs.value = res.catalogs
      catalogsTotal.value = res.pagination.total
    } else if (activeTab.value === 'videos') {
      const res = await adminApi.listVideos({ limit, offset: offset.value, q })
      videos.value = res.videos
      videosTotal.value = res.pagination.total
    } else if (activeTab.value === 'annotations') {
      const res = await adminApi.listAnnotations({ limit, offset: offset.value, q })
      annotations.value = res.annotations
      annotationsTotal.value = res.pagination.total
    } else {
      const res = await usersApi.list({ limit, offset: offset.value, username: q })
      users.value = res.users
      usersTotal.value = res.pagination.total
    }
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to load moderation data.', 'error')
  } finally {
    loading.value = false
  }
}

async function loadInitialCounts() {
  loading.value = true
  try {
    const [cRes, vRes, aRes, uRes] = await Promise.all([
      catalogsApi.list({ limit: 10, offset: 0 }),
      adminApi.listVideos({ limit: 1, offset: 0 }),
      adminApi.listAnnotations({ limit: 1, offset: 0 }),
      usersApi.list({ limit: 1, offset: 0 }),
    ])
    catalogs.value = cRes.catalogs
    catalogsTotal.value = cRes.pagination.total
    videosTotal.value = vRes.pagination.total
    annotationsTotal.value = aRes.pagination.total
    usersTotal.value = uRes.pagination.total
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to load moderation counts.', 'error')
  } finally {
    loading.value = false
  }
}

watch(activeTab, () => {
  offset.value = 0
  void loadTab()
})

function handleFilter() {
  offset.value = 0
  void loadTab()
}

function handlePageChange(newOffset: number) {
  offset.value = newOffset
  void loadTab()
}

async function handleSaveCatalog(payload: CatalogPayload) {
  if (!editingCatalog.value) return
  savingCatalog.value = true
  try {
    await catalogsApi.update(editingCatalog.value.id, payload)
    editingCatalog.value = null
    showToast('Catalog updated.', 'success')
    await loadTab()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update catalog.', 'error')
  } finally {
    savingCatalog.value = false
  }
}

async function handleSaveVideo(payload: VideoPayload) {
  if (!editingVideo.value) return
  savingVideo.value = true
  try {
    await videosApi.update(editingVideo.value.catalog_id, editingVideo.value.id, payload)
    editingVideo.value = null
    showToast('Video updated.', 'success')
    await loadTab()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update video.', 'error')
  } finally {
    savingVideo.value = false
  }
}

async function handleSaveAnnotation(payload: AnnotationPayload) {
  if (!editingAnnotation.value) return
  savingAnnotation.value = true
  try {
    await annotationsApi.update(
      editingAnnotation.value.catalog_id,
      editingAnnotation.value.video_id,
      editingAnnotation.value.id,
      payload,
    )
    editingAnnotation.value = null
    showToast('Annotation updated.', 'success')
    await loadTab()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update annotation.', 'error')
  } finally {
    savingAnnotation.value = false
  }
}

async function handleSaveUser(payload: UserUpdatePayload) {
  if (!editingUser.value) return
  savingUser.value = true
  try {
    await usersApi.update(editingUser.value.id, payload)
    editingUser.value = null
    showToast('User updated.', 'success')
    await loadTab()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update user.', 'error')
  } finally {
    savingUser.value = false
  }
}

async function handleConfirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    const target = deleteTarget.value
    if (target.type === 'catalog') {
      await catalogsApi.remove(target.item.id)
      catalogsTotal.value = Math.max(0, catalogsTotal.value - 1)
    } else if (target.type === 'video') {
      await videosApi.remove(target.item.catalog_id, target.item.id)
      videosTotal.value = Math.max(0, videosTotal.value - 1)
    } else if (target.type === 'annotation') {
      await annotationsApi.remove(target.item.catalog_id, target.item.video_id, target.item.id)
      annotationsTotal.value = Math.max(0, annotationsTotal.value - 1)
    } else if (target.type === 'user') {
      await usersApi.remove(target.item.id)
      usersTotal.value = Math.max(0, usersTotal.value - 1)
    }
    const newTotal = currentTotal()
    if (offset.value >= newTotal && offset.value >= limit) {
      offset.value = Math.max(0, offset.value - limit)
    }
    deleteTarget.value = null
    showToast('Record deleted.', 'success')
    await loadTab()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Delete failed.', 'error')
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  void loadInitialCounts()
})
</script>

<template>
  <div class="flex flex-col gap-gutter-lg">
    <!-- Header -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md border-b border-outline-variant pb-gutter-sm">
      <div>
        <h1 class="font-headline text-headline-lg text-on-surface">
          Admin content &amp; user moderation
        </h1>
        <p class="font-body text-body-sm text-on-surface-variant">
          Inspect, edit, and remove catalogs, videos, annotations, and user roles.
        </p>
      </div>

      <form class="flex items-center gap-gutter-sm w-full sm:w-auto" @submit.prevent="handleFilter">
        <input
          v-model="searchQuery"
          type="search"
          placeholder="Filter by title, text, or user..."
          class="flex-1 sm:w-64 px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
        />
        <button
          type="submit"
          class="px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer"
        >
          Filter
        </button>
      </form>
    </div>

    <!-- Entity Tabs -->
    <section class="flex flex-col gap-gutter-md">
      <div class="flex flex-wrap border-b border-outline-variant">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          type="button"
          :class="[
            'px-gutter-md py-gutter-sm border-b-2 font-label text-label-lg cursor-pointer',
            activeTab === tab.id
              ? 'border-primary text-primary'
              : 'border-transparent text-on-surface-variant hover:text-on-surface',
          ]"
          @click="activeTab = tab.id"
        >
          {{ tab.label }} ({{ tab.count }})
        </button>
      </div>

      <LoadingSpinner v-if="loading" label="Loading moderation table..." />

      <!-- Catalogs Table -->
      <div
        v-else-if="activeTab === 'catalogs'"
        class="w-full overflow-x-auto bg-surface-container-lowest border border-outline-variant rounded-md"
      >
        <table class="w-full text-left border-collapse">
          <thead class="bg-surface-container border-b border-outline-variant">
            <tr>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Catalog title
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Owner
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Visibility
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Videos
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-variant">
            <tr v-if="catalogs.length === 0">
              <td colspan="5" class="px-gutter-md py-gutter-md font-body text-body-sm text-on-surface-variant text-center">
                No catalogs found.
              </td>
            </tr>
            <tr
              v-for="cat in catalogs"
              :key="cat.id"
              class="hover:bg-surface-container-low"
            >
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface">
                <RouterLink :to="`/catalogs/${cat.id}`" class="text-primary hover:underline">
                  {{ cat.name }}
                </RouterLink>
              </td>
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant">
                @{{ cat.owner_username || 'user' }}
              </td>
              <td class="px-gutter-md py-gutter-sm">
                <span
                  :class="[
                    'px-gutter-sm py-gutter-xs border rounded-sm font-label text-label-sm',
                    cat.is_public
                      ? 'bg-surface-container border-outline-variant text-on-surface-variant'
                      : 'bg-rose-tint border-old-rose text-on-rose-tint',
                  ]"
                >
                  {{ cat.is_public ? 'Public' : 'Private' }}
                </span>
              </td>
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant tabular-nums">
                {{ cat.video_count ?? 0 }}
              </td>
              <td class="px-gutter-md py-gutter-sm text-right">
                <div class="inline-flex items-center gap-gutter-xs">
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="editingCatalog = cat"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                    @click="deleteTarget = { type: 'catalog', item: cat }"
                  >
                    Remove
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Videos Table -->
      <div
        v-else-if="activeTab === 'videos'"
        class="w-full overflow-x-auto bg-surface-container-lowest border border-outline-variant rounded-md"
      >
        <table class="w-full text-left border-collapse">
          <thead class="bg-surface-container border-b border-outline-variant">
            <tr>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Video title
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Catalog
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Added by
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Notes
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-variant">
            <tr v-if="videos.length === 0">
              <td colspan="5" class="px-gutter-md py-gutter-md font-body text-body-sm text-on-surface-variant text-center">
                No videos found.
              </td>
            </tr>
            <tr
              v-for="vid in videos"
              :key="vid.id"
              class="hover:bg-surface-container-low"
            >
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface">
                {{ vid.title }}
              </td>
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface-variant">
                <RouterLink :to="`/catalogs/${vid.catalog_id}`" class="text-primary hover:underline">
                  {{ vid.catalog_name }}
                </RouterLink>
              </td>
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant">
                @{{ vid.owner_username || 'user' }}
              </td>
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant tabular-nums">
                {{ vid.annotation_count }}
              </td>
              <td class="px-gutter-md py-gutter-sm text-right">
                <div class="inline-flex items-center gap-gutter-xs">
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="editingVideo = vid"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                    @click="deleteTarget = { type: 'video', item: vid }"
                  >
                    Remove
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Annotations Table -->
      <div
        v-else-if="activeTab === 'annotations'"
        class="w-full overflow-x-auto bg-surface-container-lowest border border-outline-variant rounded-md"
      >
        <table class="w-full text-left border-collapse">
          <thead class="bg-surface-container border-b border-outline-variant">
            <tr>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Interval
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Annotation text
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Video
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Author
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-variant">
            <tr v-if="annotations.length === 0">
              <td colspan="5" class="px-gutter-md py-gutter-md font-body text-body-sm text-on-surface-variant text-center">
                No annotations found.
              </td>
            </tr>
            <tr
              v-for="ann in annotations"
              :key="ann.id"
              class="hover:bg-surface-container-low"
            >
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant tabular-nums whitespace-nowrap">
                {{ formatTimestamp(ann.from_dur) }} - {{ formatTimestamp(ann.to_dur) }}
              </td>
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface">
                {{ ann.text }}
              </td>
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface-variant">
                <RouterLink :to="`/catalogs/${ann.catalog_id}`" class="text-primary hover:underline">
                  {{ ann.video_title }}
                </RouterLink>
              </td>
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface-variant">
                @{{ ann.author_username || 'user' }}
              </td>
              <td class="px-gutter-md py-gutter-sm text-right">
                <div class="inline-flex items-center gap-gutter-xs">
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="editingAnnotation = ann"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                    @click="deleteTarget = { type: 'annotation', item: ann }"
                  >
                    Remove
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Users Table -->
      <div
        v-else
        class="w-full overflow-x-auto bg-surface-container-lowest border border-outline-variant rounded-md"
      >
        <table class="w-full text-left border-collapse">
          <thead class="bg-surface-container border-b border-outline-variant">
            <tr>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Username
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Email
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                Role
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface">
                2FA
              </th>
              <th scope="col" class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-variant">
            <tr v-if="users.length === 0">
              <td colspan="5" class="px-gutter-md py-gutter-md font-body text-body-sm text-on-surface-variant text-center">
                No users found.
              </td>
            </tr>
            <tr
              v-for="u in users"
              :key="u.id"
              class="hover:bg-surface-container-low"
            >
              <td class="px-gutter-md py-gutter-sm font-mono text-mono-sm text-on-surface">
                @{{ u.username }}
              </td>
              <td class="px-gutter-md py-gutter-sm font-body text-body-sm text-on-surface-variant">
                {{ u.email }}
              </td>
              <td class="px-gutter-md py-gutter-sm">
                <span class="px-gutter-sm py-gutter-xs bg-surface-container border border-outline-variant rounded-sm font-mono text-mono-sm text-on-surface">
                  {{ u.role }}
                </span>
              </td>
              <td class="px-gutter-md py-gutter-sm font-label text-label-sm text-on-surface-variant">
                {{ u.is_totp_enabled ? 'Enabled' : 'Off' }}
              </td>
              <td class="px-gutter-md py-gutter-sm text-right">
                <div class="inline-flex items-center gap-gutter-xs">
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="editingUser = u"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    :disabled="u.id === currentUser?.id"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer disabled:opacity-40"
                    @click="deleteTarget = { type: 'user', item: u }"
                  >
                    Remove
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <PaginationBar :offset="offset" :limit="limit" :total="currentTotal()" @change="handlePageChange" />
    </section>

    <!-- Modals -->
    <CatalogFormModal
      :open="Boolean(editingCatalog)"
      :catalog="editingCatalog"
      :loading="savingCatalog"
      @close="editingCatalog = null"
      @save="handleSaveCatalog"
    />

    <VideoFormModal
      :open="Boolean(editingVideo)"
      :video="editingVideo"
      :loading="savingVideo"
      @close="editingVideo = null"
      @save="handleSaveVideo"
    />

    <AnnotationFormModal
      :open="Boolean(editingAnnotation)"
      :annotation="editingAnnotation"
      :loading="savingAnnotation"
      @close="editingAnnotation = null"
      @save="handleSaveAnnotation"
    />

    <UserEditModal
      :open="Boolean(editingUser)"
      :user="editingUser"
      :loading="savingUser"
      @close="editingUser = null"
      @save="handleSaveUser"
    />

    <ConfirmDeleteModal
      :open="Boolean(deleteTarget)"
      title="Confirm removal"
      :message="
        deleteTarget?.type === 'catalog'
          ? `Remove catalog '${deleteTarget.item.name}'?`
          : deleteTarget?.type === 'video'
            ? `Remove video '${deleteTarget.item.title}'?`
            : deleteTarget?.type === 'user'
              ? `Remove user '@${deleteTarget.item.username}'?`
              : 'Remove this annotation?'
      "
      confirm-label="Remove"
      :loading="deleting"
      @close="deleteTarget = null"
      @confirm="handleConfirmDelete"
    />
  </div>
</template>
