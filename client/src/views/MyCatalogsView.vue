<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ApiError } from '@/api/client'
import { catalogsApi, videosApi } from '@/api/endpoints'
import CatalogFormModal from '@/components/CatalogFormModal.vue'
import ConfirmDeleteModal from '@/components/ConfirmDeleteModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import type { Catalog, CatalogPayload } from '@/types/api'
import { isSafeHttpUrl } from '@/utils/youtube'

const { isAdmin } = useAuth()
const { showToast } = useToast()

const catalogs = ref<Catalog[]>([])
const total = ref(0)
const limit = 20
const offset = ref(0)
const loading = ref(false)

// Quick inline Create Catalog form
const newCatalogTitle = ref('')
const newCatalogVisibility = ref<'private' | 'public'>('public')
const newCatalogDescription = ref('')
const creatingCatalog = ref(false)

// Quick inline Add Video form
const targetCatalogId = ref<number | ''>('')
const newVideoTitle = ref('')
const newVideoUrl = ref('')
const newVideoDuration = ref<number>(0)
const addingVideo = ref(false)

// Modals
const editModalOpen = ref(false)
const editingCatalog = ref<Catalog | null>(null)
const savingCatalogEdit = ref(false)

const deleteModalOpen = ref(false)
const deletingCatalog = ref<Catalog | null>(null)
const deletingInProgress = ref(false)

const totalVideosCount = computed(() =>
  catalogs.value.reduce((acc, c) => acc + (c.video_count ?? 0), 0),
)

async function loadMyCatalogs() {
  loading.value = true
  try {
    const res = await catalogsApi.list({
      limit,
      offset: offset.value,
      mine: !isAdmin.value,
    })
    catalogs.value = res.catalogs
    total.value = res.pagination.total
    if (res.catalogs.length === 0) {
      targetCatalogId.value = ''
    } else if (!res.catalogs.some((c) => c.id === targetCatalogId.value)) {
      targetCatalogId.value = res.catalogs[0].id
    }
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to load catalogs.', 'error')
  } finally {
    loading.value = false
  }
}

async function handleCreateCatalogInline() {
  const name = newCatalogTitle.value.trim()
  if (!name) {
    showToast('Catalog title is required.', 'error')
    return
  }
  creatingCatalog.value = true
  try {
    const created = await catalogsApi.create({
      name,
      description: newCatalogDescription.value.trim() || null,
      is_public: newCatalogVisibility.value === 'public',
    })
    newCatalogTitle.value = ''
    newCatalogDescription.value = ''
    showToast(`Created catalog "${created.name}".`, 'success')
    await loadMyCatalogs()
    targetCatalogId.value = created.id
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Could not create catalog.', 'error')
  } finally {
    creatingCatalog.value = false
  }
}

async function handleAddVideoInline() {
  if (!targetCatalogId.value) {
    showToast('Select a target catalog first.', 'error')
    return
  }
  const title = newVideoTitle.value.trim()
  const url = newVideoUrl.value.trim()
  if (!title) {
    showToast('Video title is required.', 'error')
    return
  }
  if (!url || !isSafeHttpUrl(url)) {
    showToast('Enter a valid http:// or https:// video URL.', 'error')
    return
  }

  addingVideo.value = true
  try {
    const created = await videosApi.create(Number(targetCatalogId.value), {
      title,
      url,
      duration: Number.isFinite(Number(newVideoDuration.value)) ? Number(newVideoDuration.value) : 0,
      description: null,
    })
    newVideoTitle.value = ''
    newVideoUrl.value = ''
    newVideoDuration.value = 0
    showToast(`Added video "${created.title}".`, 'success')
    await loadMyCatalogs()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Could not add video.', 'error')
  } finally {
    addingVideo.value = false
  }
}

async function toggleVisibility(catalog: Catalog) {
  try {
    const updated = await catalogsApi.update(catalog.id, {
      name: catalog.name,
      description: catalog.description,
      is_public: !catalog.is_public,
    })
    catalogs.value = catalogs.value.map((c) => (c.id === catalog.id ? updated : c))
    showToast(
      `"${updated.name}" is now ${updated.is_public ? 'public' : 'private'}.`,
      'success',
    )
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update visibility.', 'error')
  }
}

function openEditModal(catalog: Catalog) {
  editingCatalog.value = catalog
  editModalOpen.value = true
}

async function handleSaveEdit(payload: CatalogPayload) {
  if (!editingCatalog.value) return
  savingCatalogEdit.value = true
  try {
    const updated = await catalogsApi.update(editingCatalog.value.id, payload)
    catalogs.value = catalogs.value.map((c) => (c.id === updated.id ? updated : c))
    editModalOpen.value = false
    showToast(`Updated "${updated.name}".`, 'success')
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update catalog.', 'error')
  } finally {
    savingCatalogEdit.value = false
  }
}

function openDeleteModal(catalog: Catalog) {
  deletingCatalog.value = catalog
  deleteModalOpen.value = true
}

async function handleConfirmDelete() {
  if (!deletingCatalog.value) return
  deletingInProgress.value = true
  try {
    await catalogsApi.remove(deletingCatalog.value.id)
    showToast(`Deleted "${deletingCatalog.value.name}".`, 'success')
    deleteModalOpen.value = false
    deletingCatalog.value = null
    if (catalogs.value.length === 1 && offset.value >= limit) {
      offset.value -= limit
    }
    await loadMyCatalogs()
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to delete catalog.', 'error')
  } finally {
    deletingInProgress.value = false
  }
}

function handlePageChange(newOffset: number) {
  offset.value = newOffset
  void loadMyCatalogs()
}

onMounted(() => {
  void loadMyCatalogs()
})
</script>

<template>
  <div class="flex flex-col gap-gutter-lg">
    <!-- Page Header -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md border-b border-outline-variant pb-gutter-sm">
      <div>
        <h1 class="font-headline text-headline-lg text-on-surface">
          {{ isAdmin ? 'Manage catalogs' : 'My catalogs' }}
        </h1>
        <p class="font-body text-body-sm text-on-surface-variant">
          Create video catalogs, add YouTube links, and control public visibility.
        </p>
      </div>
      <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
        {{ total }} catalogs · {{ totalVideosCount }} videos
      </span>
    </div>

    <!-- Creation Forms -->
    <section class="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
      <!-- Create Catalog Form -->
      <form
        class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-md"
        @submit.prevent="handleCreateCatalogInline"
      >
        <h2 class="font-headline text-headline-md text-on-surface border-b border-outline-variant pb-gutter-xs">
          Create new catalog
        </h2>
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-gutter-sm items-end">
          <label class="sm:col-span-2 flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">Catalog title *</span>
            <input
              v-model="newCatalogTitle"
              type="text"
              required
              maxlength="100"
              placeholder="e.g. Compiler Design Notes"
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            />
          </label>
          <label class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">Visibility</span>
            <select
              v-model="newCatalogVisibility"
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            >
              <option value="public">Public</option>
              <option value="private">Private</option>
            </select>
          </label>
        </div>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-sm text-on-surface">Description</span>
          <textarea
            v-model="newCatalogDescription"
            rows="2"
            placeholder="Optional description..."
            class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
          />
        </label>

        <div class="flex justify-end">
          <button
            type="submit"
            :disabled="creatingCatalog"
            class="inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
          >
            <LoadingSpinner v-if="creatingCatalog" inline light />
            <span>Create catalog</span>
          </button>
        </div>
      </form>

      <!-- Add Video to Catalog Form -->
      <form
        class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-md"
        @submit.prevent="handleAddVideoInline"
      >
        <h2 class="font-headline text-headline-md text-on-surface border-b border-outline-variant pb-gutter-xs">
          Add YouTube video
        </h2>
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-gutter-sm items-end">
          <label class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">Target catalog *</span>
            <select
              v-model="targetCatalogId"
              required
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            >
              <option value="" disabled>Select catalog</option>
              <option v-for="cat in catalogs" :key="cat.id" :value="cat.id">
                {{ cat.name }}
              </option>
            </select>
          </label>
          <label class="sm:col-span-2 flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">Video title *</span>
            <input
              v-model="newVideoTitle"
              type="text"
              required
              minlength="1"
              maxlength="255"
              placeholder="e.g. Lecture 6: Raft Consensus"
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            />
          </label>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-gutter-sm items-end">
          <label class="sm:col-span-2 flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">YouTube video URL *</span>
            <input
              v-model="newVideoUrl"
              type="url"
              required
              maxlength="500"
              placeholder="https://www.youtube.com/watch?v=..."
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            />
          </label>
          <label class="flex flex-col gap-gutter-xs">
            <span class="font-label text-label-sm text-on-surface">Duration (s)</span>
            <input
              v-model.number="newVideoDuration"
              type="number"
              min="0"
              step="1"
              placeholder="600"
              class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm focus:border-primary focus:outline-none"
            />
          </label>
        </div>

        <div class="flex justify-end">
          <button
            type="submit"
            :disabled="addingVideo || catalogs.length === 0"
            class="inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
          >
            <LoadingSpinner v-if="addingVideo" inline light />
            <span v-else class="material-symbols-outlined text-title-md" aria-hidden="true">add</span>
            <span>Add video</span>
          </button>
        </div>
      </form>
    </section>

    <!-- Loading -->
    <LoadingSpinner v-if="loading" label="Loading catalogs..." />

    <!-- Empty -->
    <div
      v-else-if="catalogs.length === 0"
      class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-lg text-center"
    >
      <p class="font-body text-body-md text-on-surface-variant">
        You haven't created any catalogs yet. Use the form above to create your first catalog.
      </p>
    </div>

    <!-- Member Catalog Cards Grid -->
    <section v-else class="grid grid-cols-1 md:grid-cols-2 gap-gutter-md items-stretch">
      <article
        v-for="catalog in catalogs"
        :key="catalog.id"
        class="h-full bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-gutter-md"
      >
        <div class="flex flex-col gap-gutter-sm">
          <header class="flex items-start justify-between gap-gutter-sm">
            <div>
              <h3 class="font-title text-title-md text-on-surface">{{ catalog.name }}</h3>
              <p class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
                {{ catalog.video_count ?? 0 }} videos · {{ catalog.annotation_count ?? 0 }} annotations
                <template v-if="isAdmin && catalog.owner_username">
                  · @{{ catalog.owner_username }}
                </template>
              </p>
            </div>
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

        <footer class="flex flex-wrap items-center justify-between gap-gutter-sm pt-gutter-sm border-t border-outline-variant">
          <RouterLink
            :to="`/catalogs/${catalog.id}`"
            class="px-gutter-md py-gutter-xs bg-primary text-on-primary rounded font-label text-label-sm hover:bg-secondary"
          >
            Open workspace
          </RouterLink>

          <div class="flex flex-wrap items-center gap-gutter-xs">
            <button
              type="button"
              class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface-variant border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
              @click="toggleVisibility(catalog)"
            >
              {{ catalog.is_public ? 'Set private' : 'Make public' }}
            </button>
            <button
              type="button"
              class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
              @click="openEditModal(catalog)"
            >
              Edit
            </button>
            <button
              type="button"
              class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
              @click="openDeleteModal(catalog)"
            >
              Delete
            </button>
          </div>
        </footer>
      </article>
    </section>

    <PaginationBar :offset="offset" :limit="limit" :total="total" @change="handlePageChange" />

    <CatalogFormModal
      :open="editModalOpen"
      :catalog="editingCatalog"
      :loading="savingCatalogEdit"
      @close="editModalOpen = false"
      @save="handleSaveEdit"
    />

    <ConfirmDeleteModal
      :open="deleteModalOpen"
      title="Delete catalog"
      :message="`Delete '${deletingCatalog?.name ?? ''}' and all of its videos, transcripts, and annotations?`"
      confirm-label="Delete catalog"
      :loading="deletingInProgress"
      @close="deleteModalOpen = false"
      @confirm="handleConfirmDelete"
    />
  </div>
</template>
