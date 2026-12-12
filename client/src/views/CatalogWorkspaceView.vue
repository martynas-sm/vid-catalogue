<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import {
  annotationsApi,
  catalogsApi,
  searchApi,
  transcriptsApi,
  videosApi,
} from '@/api/endpoints'
import AnnotationFormModal from '@/components/AnnotationFormModal.vue'
import CatalogFormModal from '@/components/CatalogFormModal.vue'
import ConfirmDeleteModal from '@/components/ConfirmDeleteModal.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import TranscriptEditorModal from '@/components/TranscriptEditorModal.vue'
import VideoFormModal from '@/components/VideoFormModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import type {
  Annotation,
  AnnotationPayload,
  Catalog,
  CatalogDashboardResponse,
  CatalogPayload,
  SearchHit,
  SearchSourceFilter,
  TranscriptChunk,
  Video,
  VideoPayload,
} from '@/types/api'
import {
  extractYouTubeId,
  formatTimestamp,
  getYouTubeEmbedUrl,
  getYouTubeThumbnail,
  isSafeHttpUrl,
  parseTimestamp,
} from '@/utils/youtube'

const route = useRoute()
const router = useRouter()
const { user, isAuthenticated, isAdmin, canCreateCatalog } = useAuth()
const { showToast } = useToast()

const catalogId = computed(() => Number(route.params.catalogId))

const dashboard = ref<CatalogDashboardResponse | null>(null)
const catalog = computed<Catalog | null>(() => dashboard.value?.catalog ?? null)
const videos = ref<Video[]>([])
const selectedVideoId = ref<number | null>(null)
const embedStartSeconds = ref<number>(0)
const playerStartSeconds = ref<number>(0)
const activeChunkId = ref<number | null>(null)
const iframeRef = ref<HTMLIFrameElement | null>(null)

const loadingWorkspace = ref(false)
const workspaceError = ref('')

// Side panel state
const sideTab = ref<'transcript' | 'annotations'>('transcript')
const transcriptChunks = ref<TranscriptChunk[]>([])
const transcriptRawText = ref('')
const loadingTranscript = ref(false)

const annotations = ref<Annotation[]>([])
const annotationFilter = ref('')
const loadingAnnotations = ref(false)

// Semantic search
const searchQuery = ref('')
const searchSource = ref<SearchSourceFilter>('all')
const searching = ref(false)
const searchHits = ref<SearchHit[] | null>(null)
const searchMode = ref('')

// Add annotation inline form
const newAnnFrom = ref('00:00')
const newAnnTo = ref('00:30')
const newAnnText = ref('')
const addingAnnotation = ref(false)

// Modals
const catalogModalOpen = ref(false)
const savingCatalog = ref(false)

const videoModalOpen = ref(false)
const editingVideo = ref<Video | null>(null)
const savingVideo = ref(false)

const annotationModalOpen = ref(false)
const editingAnnotation = ref<Annotation | null>(null)
const savingAnnotation = ref(false)

const transcriptModalOpen = ref(false)
const savingTranscript = ref(false)
const fetchingTranscript = ref(false)

const deleteTarget = ref<
  | { type: 'video'; item: Video }
  | { type: 'annotation'; item: Annotation }
  | { type: 'catalog'; item: Catalog }
  | null
>(null)
const deleting = ref(false)

const activeVideo = computed<Video | null>(
  () => videos.value.find((v) => v.id === selectedVideoId.value) ?? null,
)

const activeYouTubeId = computed(() =>
  activeVideo.value ? extractYouTubeId(activeVideo.value.url) : null,
)

const activeEmbedUrl = computed(() =>
  activeVideo.value
    ? getYouTubeEmbedUrl(activeVideo.value.url, embedStartSeconds.value)
    : null,
)

const canManageCatalog = computed(() => {
  if (!isAuthenticated.value || !user.value || !catalog.value) return false
  if (isAdmin.value) return true
  return user.value.role !== 'viewer' && catalog.value.user_id === user.value.id
})

function canManageAnnotation(ann: Annotation): boolean {
  if (!isAuthenticated.value || !user.value) return false
  return isAdmin.value || ann.user_id === user.value.id
}

const filteredAnnotations = computed(() => {
  const q = annotationFilter.value.trim().toLowerCase()
  if (!q) return annotations.value
  return annotations.value.filter(
    (a) =>
      a.text.toLowerCase().includes(q) ||
      (a.author_username ?? '').toLowerCase().includes(q),
  )
})

async function loadWorkspace() {
  if (!Number.isFinite(catalogId.value) || catalogId.value <= 0) {
    workspaceError.value = 'Invalid catalog ID.'
    return
  }

  loadingWorkspace.value = true
  workspaceError.value = ''
  searchHits.value = null
  try {
    const [dashRes, vidsRes] = await Promise.all([
      catalogsApi.dashboard(catalogId.value),
      videosApi.list(catalogId.value, { limit: 100 }),
    ])
    dashboard.value = dashRes
    videos.value = vidsRes.videos

    if (vidsRes.videos.length > 0) {
      const hasCurrent = vidsRes.videos.some((v) => v.id === selectedVideoId.value)
      if (!hasCurrent) {
        selectedVideoId.value = vidsRes.videos[0].id
        embedStartSeconds.value = 0
        playerStartSeconds.value = 0
      }
      await loadActiveVideoDetails()
    } else {
      selectedVideoId.value = null
      embedStartSeconds.value = 0
      playerStartSeconds.value = 0
      transcriptChunks.value = []
      transcriptRawText.value = ''
      annotations.value = []
    }
  } catch (err) {
    dashboard.value = null
    videos.value = []
    workspaceError.value =
      err instanceof ApiError ? err.detail : 'Failed to load catalog workspace.'
  } finally {
    loadingWorkspace.value = false
  }
}

async function loadActiveVideoDetails() {
  if (!selectedVideoId.value) return
  const vidId = selectedVideoId.value

  loadingTranscript.value = true
  loadingAnnotations.value = true
  try {
    const [trRes, annRes] = await Promise.all([
      transcriptsApi.get(catalogId.value, vidId),
      annotationsApi.list(catalogId.value, vidId, { limit: 100 }),
    ])
    if (selectedVideoId.value !== vidId) return
    transcriptChunks.value = trRes.chunks
    transcriptRawText.value = trRes.raw_text
    annotations.value = annRes.annotations
  } catch (err) {
    if (selectedVideoId.value === vidId) {
      showToast(err instanceof ApiError ? err.detail : 'Failed to load video data.', 'error')
    }
  } finally {
    if (selectedVideoId.value === vidId) {
      loadingTranscript.value = false
      loadingAnnotations.value = false
    }
  }
}

function selectVideo(video: Video, startSec = 0) {
  const targetSec = Math.max(0, Math.floor(startSec))
  const switching = selectedVideoId.value !== video.id
  selectedVideoId.value = video.id
  activeChunkId.value = null
  if (switching) {
    embedStartSeconds.value = targetSec
    playerStartSeconds.value = targetSec
    void loadActiveVideoDetails()
  } else {
    seekPlayer(targetSec)
  }
}

function seekPlayer(seconds: number) {
  const targetSec = Math.max(0, Math.floor(seconds))
  playerStartSeconds.value = targetSec
  if (iframeRef.value?.contentWindow) {
    iframeRef.value.contentWindow.postMessage(
      JSON.stringify({
        event: 'command',
        func: 'seekTo',
        args: [targetSec, true],
      }),
      '*',
    )
    iframeRef.value.contentWindow.postMessage(
      JSON.stringify({
        event: 'command',
        func: 'playVideo',
        args: [],
      }),
      '*',
    )
  }
}

function handleChunkClick(chunk: TranscriptChunk) {
  activeChunkId.value = chunk.id
  newAnnFrom.value = formatTimestamp(chunk.start_time)
  newAnnTo.value = formatTimestamp(Math.max(chunk.end_time, chunk.start_time + 15))
  seekPlayer(chunk.start_time)
}

async function handleSearch() {
  const q = searchQuery.value.trim()
  if (!q) {
    searchHits.value = null
    return
  }
  searching.value = true
  try {
    const res = await searchApi.searchCatalog(catalogId.value, {
      q,
      limit: 12,
      source: searchSource.value,
    })
    searchHits.value = res.results
    searchMode.value = res.search_mode
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Search failed.', 'error')
  } finally {
    searching.value = false
  }
}

function clearSearch() {
  searchQuery.value = ''
  searchHits.value = null
  searchMode.value = ''
}

async function handleHitClick(hit: SearchHit) {
  const targetVideo = videos.value.find((v) => v.id === hit.video_id)
  if (targetVideo) {
    const targetSec = Math.max(0, Math.floor(hit.start_time))
    if (selectedVideoId.value !== targetVideo.id) {
      selectedVideoId.value = targetVideo.id
      embedStartSeconds.value = targetSec
      playerStartSeconds.value = targetSec
      await loadActiveVideoDetails()
    } else {
      seekPlayer(targetSec)
    }
  }
  if (hit.source_type === 'transcript') {
    sideTab.value = 'transcript'
    activeChunkId.value = hit.source_id
  } else {
    sideTab.value = 'annotations'
  }
}

async function handleAddAnnotation() {
  if (!activeVideo.value) return
  const fromSec = parseTimestamp(newAnnFrom.value)
  const toSec = parseTimestamp(newAnnTo.value)
  if (fromSec === null || toSec === null) {
    showToast('Use MM:SS, HH:MM:SS, or seconds for timestamps.', 'error')
    return
  }
  if (fromSec > toSec) {
    showToast('Start time cannot be greater than end time.', 'error')
    return
  }
  const text = newAnnText.value.trim()
  if (!text) {
    showToast('Annotation note is required.', 'error')
    return
  }

  addingAnnotation.value = true
  try {
    const created = await annotationsApi.create(catalogId.value, activeVideo.value.id, {
      from_dur: fromSec,
      to_dur: toSec,
      text,
    })
    annotations.value = [...annotations.value, created]
    newAnnText.value = ''
    sideTab.value = 'annotations'
    showToast('Annotation saved.', 'success')
    dashboard.value = await catalogsApi.dashboard(catalogId.value)
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Could not save annotation.', 'error')
  } finally {
    addingAnnotation.value = false
  }
}

async function handleSaveCatalog(payload: CatalogPayload) {
  savingCatalog.value = true
  try {
    const updated = await catalogsApi.update(catalogId.value, payload)
    if (dashboard.value) {
      dashboard.value = { ...dashboard.value, catalog: updated }
    }
    catalogModalOpen.value = false
    showToast('Catalog updated.', 'success')
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update catalog.', 'error')
  } finally {
    savingCatalog.value = false
  }
}

function openCreateVideoModal() {
  editingVideo.value = null
  videoModalOpen.value = true
}

function openEditVideoModal(video: Video) {
  editingVideo.value = video
  videoModalOpen.value = true
}

async function handleSaveVideo(payload: VideoPayload) {
  savingVideo.value = true
  try {
    if (editingVideo.value) {
      const updated = await videosApi.update(catalogId.value, editingVideo.value.id, payload)
      videos.value = videos.value.map((v) => (v.id === updated.id ? updated : v))
      showToast(`Updated "${updated.title}".`, 'success')
    } else {
      const created = await videosApi.create(catalogId.value, payload)
      videos.value = [...videos.value, created]
      selectedVideoId.value = created.id
      embedStartSeconds.value = 0
      playerStartSeconds.value = 0
      await loadActiveVideoDetails()
      showToast(`Added "${created.title}".`, 'success')
    }
    dashboard.value = await catalogsApi.dashboard(catalogId.value)
    videoModalOpen.value = false
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to save video.', 'error')
  } finally {
    savingVideo.value = false
  }
}

function openEditAnnotationModal(ann: Annotation) {
  editingAnnotation.value = ann
  annotationModalOpen.value = true
}

async function handleSaveAnnotation(payload: AnnotationPayload) {
  if (!activeVideo.value || !editingAnnotation.value) return
  savingAnnotation.value = true
  try {
    const updated = await annotationsApi.update(
      catalogId.value,
      activeVideo.value.id,
      editingAnnotation.value.id,
      payload,
    )
    annotations.value = annotations.value.map((a) => (a.id === updated.id ? updated : a))
    annotationModalOpen.value = false
    showToast('Annotation updated.', 'success')
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to update annotation.', 'error')
  } finally {
    savingAnnotation.value = false
  }
}

async function handleSaveTranscript(rawText: string) {
  if (!activeVideo.value) return
  savingTranscript.value = true
  try {
    const res = await transcriptsApi.update(catalogId.value, activeVideo.value.id, {
      raw_text: rawText,
    })
    transcriptChunks.value = res.chunks
    transcriptRawText.value = res.raw_text
    transcriptModalOpen.value = false
    showToast(`Saved ${res.chunks.length} transcript chunks.`, 'success')
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to save transcript.', 'error')
  } finally {
    savingTranscript.value = false
  }
}

async function handleFetchYouTubeTranscript() {
  if (!activeVideo.value) return
  fetchingTranscript.value = true
  try {
    const res = await transcriptsApi.fetchFromYouTube(catalogId.value, activeVideo.value.id)
    transcriptChunks.value = res.chunks
    transcriptRawText.value = res.raw_text
    transcriptModalOpen.value = false
    showToast(`Fetched ${res.chunks.length} transcript chunks from YouTube.`, 'success')
  } catch (err) {
    showToast(
      err instanceof ApiError
        ? err.detail
        : 'Could not auto-fetch YouTube captions. Paste transcript manually.',
      'error',
    )
  } finally {
    fetchingTranscript.value = false
  }
}

async function handleClearTranscript() {
  if (!activeVideo.value) return
  savingTranscript.value = true
  try {
    await transcriptsApi.remove(catalogId.value, activeVideo.value.id)
    transcriptChunks.value = []
    transcriptRawText.value = ''
    transcriptModalOpen.value = false
    showToast('Transcript cleared.', 'info')
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Failed to clear transcript.', 'error')
  } finally {
    savingTranscript.value = false
  }
}

async function handleConfirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    if (deleteTarget.value.type === 'video') {
      const targetId = deleteTarget.value.item.id
      await videosApi.remove(catalogId.value, targetId)
      videos.value = videos.value.filter((v) => v.id !== targetId)
      if (selectedVideoId.value === targetId) {
        selectedVideoId.value = videos.value[0]?.id ?? null
        embedStartSeconds.value = 0
        playerStartSeconds.value = 0
        if (selectedVideoId.value) {
          await loadActiveVideoDetails()
        } else {
          transcriptChunks.value = []
          transcriptRawText.value = ''
          annotations.value = []
        }
      }
      dashboard.value = await catalogsApi.dashboard(catalogId.value)
      showToast('Video removed.', 'success')
    } else if (deleteTarget.value.type === 'annotation' && activeVideo.value) {
      const annId = deleteTarget.value.item.id
      await annotationsApi.remove(catalogId.value, activeVideo.value.id, annId)
      annotations.value = annotations.value.filter((a) => a.id !== annId)
      dashboard.value = await catalogsApi.dashboard(catalogId.value)
      showToast('Annotation deleted.', 'success')
    } else if (deleteTarget.value.type === 'catalog') {
      await catalogsApi.remove(catalogId.value)
      showToast('Catalog deleted.', 'success')
      await router.push(canCreateCatalog.value ? '/catalogs' : '/')
    }
    deleteTarget.value = null
  } catch (err) {
    showToast(err instanceof ApiError ? err.detail : 'Delete failed.', 'error')
  } finally {
    deleting.value = false
  }
}

watch(catalogId, () => {
  selectedVideoId.value = null
  embedStartSeconds.value = 0
  playerStartSeconds.value = 0
  void loadWorkspace()
})

watch(
  () => user.value?.id ?? null,
  () => {
    void loadWorkspace()
  },
)

onMounted(() => {
  void loadWorkspace()
})
</script>

<template>
  <div class="flex flex-col gap-gutter-lg">
    <LoadingSpinner v-if="loadingWorkspace" label="Loading catalog workspace..." />

    <div
      v-else-if="workspaceError"
      class="bg-error-container border border-error rounded-md p-gutter-lg flex flex-col gap-gutter-md"
    >
      <p class="font-body text-body-md text-on-error-container">{{ workspaceError }}</p>
      <div class="flex gap-gutter-sm">
        <RouterLink
          to="/"
          class="px-gutter-md py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm"
        >
          Back to Public catalogs
        </RouterLink>
      </div>
    </div>

    <template v-else-if="catalog && dashboard">
      <!-- Catalog Header + Semantic Search Bar -->
      <section class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-md">
        <div class="flex flex-wrap items-center justify-between gap-gutter-md">
          <div class="flex flex-wrap items-center gap-gutter-sm">
            <RouterLink
              :to="canCreateCatalog ? '/catalogs' : '/'"
              class="font-label text-label-sm text-primary hover:underline"
            >
              {{ canCreateCatalog ? 'My catalogs' : 'Public catalogs' }}
            </RouterLink>
            <span class="font-mono text-mono-sm text-on-surface-variant">/</span>
            <h1 class="font-headline text-headline-md text-on-surface">{{ catalog.name }}</h1>
            <span
              :class="[
                'px-gutter-sm py-gutter-xs border rounded-sm font-label text-label-sm',
                catalog.is_public
                  ? 'bg-surface-container border-outline-variant text-on-surface-variant'
                  : 'bg-rose-tint border-old-rose text-on-rose-tint',
              ]"
            >
              {{ catalog.is_public ? 'Public' : 'Private' }}
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-gutter-sm">
            <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
              {{ dashboard.stats.total_videos }} videos · {{ dashboard.stats.total_annotations }} annotations
            </span>
            <template v-if="canManageCatalog">
              <button
                type="button"
                class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
                @click="catalogModalOpen = true"
              >
                Edit catalog
              </button>
              <button
                type="button"
                class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                @click="deleteTarget = { type: 'catalog', item: catalog }"
              >
                Delete catalog
              </button>
            </template>
          </div>
        </div>

        <p v-if="catalog.description" class="font-body text-body-sm text-on-surface-variant">
          {{ catalog.description }}
        </p>

        <!-- Catalog-level Semantic Search -->
        <form class="flex flex-col gap-gutter-sm" @submit.prevent="handleSearch">
          <div class="flex flex-col sm:flex-row gap-gutter-sm">
            <div class="relative flex-1 flex items-center">
              <span
                class="material-symbols-outlined text-title-md text-on-surface-variant absolute left-gutter-sm pointer-events-none"
                aria-hidden="true"
              >
                search
              </span>
              <input
                v-model="searchQuery"
                type="search"
                placeholder="Semantic search across catalog transcripts and annotations..."
                class="w-full pl-8 pr-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
              />
            </div>

            <div class="flex items-center gap-gutter-sm">
              <button
                type="submit"
                :disabled="searching"
                class="inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
              >
                <LoadingSpinner v-if="searching" inline light />
                <span>Search catalog</span>
              </button>
              <button
                v-if="searchHits !== null"
                type="button"
                class="px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-label text-label-sm hover:bg-surface-container cursor-pointer"
                @click="clearSearch"
              >
                Clear
              </button>
            </div>
          </div>

          <!-- Source Radio Filters -->
          <div class="flex flex-wrap items-center gap-gutter-md">
            <span class="font-label text-label-sm text-on-surface-variant">Search scope:</span>
            <label class="inline-flex items-center gap-gutter-xs cursor-pointer font-label text-label-sm text-on-surface">
              <input v-model="searchSource" type="radio" value="all" class="accent-dusk-blue" />
              <span>All (transcripts + annotations)</span>
            </label>
            <label class="inline-flex items-center gap-gutter-xs cursor-pointer font-label text-label-sm text-on-surface">
              <input v-model="searchSource" type="radio" value="transcript" class="accent-dusk-blue" />
              <span>Transcripts only</span>
            </label>
            <label class="inline-flex items-center gap-gutter-xs cursor-pointer font-label text-label-sm text-on-surface">
              <input v-model="searchSource" type="radio" value="annotation" class="accent-dusk-blue" />
              <span>Annotations only</span>
            </label>
          </div>
        </form>

        <!-- Semantic Search Matches Strip -->
        <div
          v-if="searchHits !== null"
          class="bg-surface-container-low border border-outline-variant rounded p-gutter-sm flex flex-col gap-gutter-xs"
        >
          <div class="flex flex-wrap items-center justify-between gap-gutter-sm">
            <span class="font-label text-label-sm text-on-surface">
              {{ searchHits.length }} {{ searchHits.length === 1 ? 'match' : 'matches' }} in this catalog
            </span>
            <span class="font-mono text-mono-sm text-on-surface-variant">
              {{ searchMode === 'vector' ? 'Vertex AI + pgvector' : 'Keyword fallback' }}
            </span>
          </div>

          <p v-if="searchHits.length === 0" class="font-body text-body-sm text-on-surface-variant py-gutter-xs">
            No transcript segments or annotations matched your query.
          </p>

          <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-gutter-sm">
            <button
              v-for="hit in searchHits"
              :key="`${hit.source_type}-${hit.source_id}`"
              type="button"
              class="text-left p-gutter-sm bg-surface-container-lowest border border-outline-variant rounded-sm hover:border-primary hover:bg-rose-tint cursor-pointer"
              @click="handleHitClick(hit)"
            >
              <div class="flex items-center justify-between gap-gutter-sm">
                <span class="font-label text-label-sm text-primary">
                  {{ hit.video_title }} · {{ hit.source_type === 'transcript' ? 'Transcript' : 'Annotation' }}
                </span>
                <span class="font-mono text-mono-sm text-tertiary tabular-nums shrink-0">
                  {{ formatTimestamp(hit.start_time) }} · {{ hit.score.toFixed(2) }}
                </span>
              </div>
              <p class="font-body text-body-sm text-on-surface-variant mt-gutter-xs">
                "{{ hit.snippet }}"
              </p>
            </button>
          </div>
        </div>
      </section>

      <!-- Player + Transcript/Annotations Workspace -->
      <section class="cn-workspace-grid grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
        <!-- Left 7 Columns -->
        <div class="lg:col-span-7 flex flex-col gap-gutter-md">
          <!-- Embedded YouTube Player Frame -->
          <div class="bg-surface-container-lowest border border-outline-variant rounded-md overflow-hidden">
            <div v-if="videos.length === 0" class="aspect-video bg-surface-container-low flex flex-col items-center justify-center gap-gutter-sm p-gutter-lg text-center">
              <span class="material-symbols-outlined text-headline-lg text-on-surface-variant" aria-hidden="true">
                video_library
              </span>
              <p class="font-body text-body-md text-on-surface-variant">
                This catalog does not have any videos yet.
              </p>
              <button
                v-if="canManageCatalog"
                type="button"
                class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm cursor-pointer"
                @click="openCreateVideoModal"
              >
                <span class="material-symbols-outlined text-body-md" aria-hidden="true">add</span>
                <span>Add first video</span>
              </button>
            </div>

            <div v-else-if="activeVideo && activeEmbedUrl && activeYouTubeId" class="aspect-video bg-on-surface">
              <iframe
                ref="iframeRef"
                :key="activeVideo.id"
                :src="activeEmbedUrl"
                :title="activeVideo.title"
                class="w-full h-full border-0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen
              />
            </div>

            <div
              v-else-if="activeVideo"
              class="aspect-video bg-surface-container-low flex flex-col items-center justify-center gap-gutter-sm p-gutter-lg text-center"
            >
              <span class="material-symbols-outlined text-headline-lg text-primary" aria-hidden="true">
                smart_display
              </span>
              <p class="font-title text-title-md text-on-surface">
                External video link (non-YouTube URL)
              </p>
              <p class="font-mono text-mono-sm text-on-surface-variant break-all max-w-md">
                {{ activeVideo.url }}
              </p>
              <a
                v-if="isSafeHttpUrl(activeVideo.url)"
                :href="activeVideo.url"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary"
              >
                <span>Open video in new tab</span>
                <span class="material-symbols-outlined text-body-md" aria-hidden="true">open_in_new</span>
              </a>
              <span
                v-else
                class="px-gutter-sm py-gutter-xs bg-error-container border border-error rounded-sm font-label text-label-sm text-on-error-container"
              >
                Unsafe or unsupported URL scheme
              </span>
            </div>

            <!-- Flat Player Status Bar -->
            <div
              v-if="activeVideo"
              class="px-gutter-md py-gutter-sm bg-surface-container border-t border-outline-variant flex flex-wrap items-center justify-between gap-gutter-md"
            >
              <span class="font-title text-title-md text-on-surface">{{ activeVideo.title }}</span>
              <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
                {{ formatTimestamp(playerStartSeconds) }} / {{ formatTimestamp(activeVideo.duration) }}
              </span>
            </div>
          </div>

          <!-- Add Time-Interval Annotation Form (available to ALL authenticated users including viewer) -->
          <template v-if="activeVideo">
            <form
              v-if="isAuthenticated"
              class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm"
              @submit.prevent="handleAddAnnotation"
            >
              <h2 class="font-title text-title-md text-on-surface">
                Add annotation for time interval
              </h2>
              <div class="grid grid-cols-2 gap-gutter-sm">
                <label class="flex flex-col gap-gutter-xs">
                  <span class="font-label text-label-sm text-on-surface">Start time (MM:SS)</span>
                  <input
                    v-model="newAnnFrom"
                    type="text"
                    required
                    placeholder="14:10"
                    class="w-full px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm tabular-nums focus:border-primary focus:outline-none"
                  />
                </label>
                <label class="flex flex-col gap-gutter-xs">
                  <span class="font-label text-label-sm text-on-surface">End time (MM:SS)</span>
                  <input
                    v-model="newAnnTo"
                    type="text"
                    required
                    placeholder="15:05"
                    class="w-full px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-mono text-mono-sm tabular-nums focus:border-primary focus:outline-none"
                  />
                </label>
              </div>
              <label class="flex flex-col gap-gutter-xs">
                <span class="font-label text-label-sm text-on-surface">Annotation note *</span>
                <textarea
                  v-model="newAnnText"
                  rows="2"
                  required
                  maxlength="1000"
                  placeholder="Write a concise note for this segment..."
                  class="w-full px-gutter-sm py-gutter-sm bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm placeholder:text-on-surface-variant focus:border-primary focus:outline-none"
                />
              </label>
              <div class="flex justify-end">
                <button
                  type="submit"
                  :disabled="addingAnnotation"
                  class="inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm bg-primary text-on-primary border border-primary rounded font-label text-label-lg hover:bg-secondary cursor-pointer disabled:opacity-60"
                >
                  <LoadingSpinner v-if="addingAnnotation" inline light />
                  <span>Save annotation</span>
                </button>
              </div>
            </form>

            <div
              v-else
              class="bg-surface-container-low border border-outline-variant rounded-md p-gutter-md flex flex-wrap items-center justify-between gap-gutter-sm"
            >
              <p class="font-body text-body-sm text-on-surface-variant">
                Sign in to save timestamped annotations on videos in this catalog.
              </p>
              <RouterLink
                to="/#auth-panel"
                class="px-gutter-md py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm"
              >
                Sign in
              </RouterLink>
            </div>
          </template>

          <!-- Videos in Catalog List -->
          <div class="bg-surface-container-lowest border border-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm">
            <div class="flex items-center justify-between gap-gutter-sm border-b border-outline-variant pb-gutter-xs">
              <h2 class="font-title text-title-md text-on-surface">
                Videos in this catalog ({{ videos.length }})
              </h2>
              <button
                v-if="canManageCatalog"
                type="button"
                class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-primary text-on-primary border border-primary rounded-sm font-label text-label-sm hover:bg-secondary cursor-pointer"
                @click="openCreateVideoModal"
              >
                <span class="material-symbols-outlined text-body-md" aria-hidden="true">add</span>
                <span>Add video</span>
              </button>
            </div>

            <p v-if="videos.length === 0" class="font-body text-body-sm text-on-surface-variant py-gutter-sm">
              No videos in this catalog yet.
            </p>

            <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm">
              <div
                v-for="(video, index) in videos"
                :key="video.id"
                :class="[
                  'border rounded-sm overflow-hidden flex flex-col justify-between',
                  video.id === selectedVideoId
                    ? 'border-primary bg-surface-container-low'
                    : 'border-outline-variant bg-surface-container-lowest hover:border-primary',
                ]"
              >
                <button
                  type="button"
                  class="w-full text-left flex flex-col cursor-pointer"
                  @click="selectVideo(video)"
                >
                  <div class="w-full border-b border-outline-variant bg-surface-container overflow-hidden">
                    <img
                      v-if="getYouTubeThumbnail(video.url)"
                      :src="getYouTubeThumbnail(video.url)!"
                      :alt="`${video.title} thumbnail`"
                      class="w-full max-w-full h-auto aspect-video object-cover"
                    />
                    <div
                      v-else
                      class="aspect-video flex items-center justify-center text-on-surface-variant"
                    >
                      <span class="material-symbols-outlined text-headline-md" aria-hidden="true">
                        smart_display
                      </span>
                    </div>
                  </div>

                  <div class="p-gutter-sm flex flex-col gap-gutter-xs min-w-0">
                    <span
                      :class="[
                        'font-label text-label-sm line-clamp-2',
                        video.id === selectedVideoId ? 'text-primary' : 'text-on-surface',
                      ]"
                    >
                      {{ index + 1 }}. {{ video.title }}
                    </span>
                    <span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">
                      {{ formatTimestamp(video.duration) }}
                    </span>
                  </div>
                </button>

                <div
                  v-if="canManageCatalog"
                  class="px-gutter-sm pb-gutter-sm pt-gutter-xs border-t border-outline-variant flex items-center justify-end gap-gutter-xs"
                >
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="openEditVideoModal(video)"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                    @click="deleteTarget = { type: 'video', item: video }"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Right 5 Columns: Transcript & Annotations Tabs -->
        <aside class="lg:col-span-5 bg-surface-container-lowest border border-outline-variant rounded-md flex flex-col">
          <div class="flex border-b border-outline-variant bg-surface-container-low">
            <button
              type="button"
              :class="[
                'flex-1 px-gutter-md py-gutter-sm border-b-2 font-label text-label-lg cursor-pointer',
                sideTab === 'transcript'
                  ? 'border-primary bg-surface-container-lowest text-primary'
                  : 'border-transparent text-on-surface-variant hover:text-on-surface',
              ]"
              @click="sideTab = 'transcript'"
            >
              Transcript ({{ transcriptChunks.length }})
            </button>
            <button
              type="button"
              :class="[
                'flex-1 px-gutter-md py-gutter-sm border-b-2 font-label text-label-lg cursor-pointer',
                sideTab === 'annotations'
                  ? 'border-primary bg-surface-container-lowest text-primary'
                  : 'border-transparent text-on-surface-variant hover:text-on-surface',
              ]"
              @click="sideTab = 'annotations'"
            >
              Annotations ({{ annotations.length }})
            </button>
          </div>

          <!-- Transcript Panel -->
          <div v-if="sideTab === 'transcript'" class="p-gutter-md flex flex-col gap-gutter-sm">
            <div v-if="activeVideo && canManageCatalog" class="flex justify-end pb-gutter-xs border-b border-outline-variant">
              <button
                type="button"
                class="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs bg-surface-container-lowest text-primary border border-primary rounded-sm font-label text-label-sm hover:bg-primary-container cursor-pointer"
                @click="transcriptModalOpen = true"
              >
                <span class="material-symbols-outlined text-body-md" aria-hidden="true">edit_note</span>
                <span>Edit / Auto-fetch transcript</span>
              </button>
            </div>

            <LoadingSpinner v-if="loadingTranscript" label="Loading transcript..." />

            <p v-else-if="!activeVideo" class="font-body text-body-sm text-on-surface-variant">
              Select or add a video to view its transcript.
            </p>

            <p v-else-if="transcriptChunks.length === 0" class="font-body text-body-sm text-on-surface-variant">
              No transcript chunks saved for this video yet.
            </p>

            <div v-else class="flex flex-col gap-gutter-xs max-h-[600px] overflow-y-auto">
              <button
                v-for="chunk in transcriptChunks"
                :key="chunk.id"
                type="button"
                :class="[
                  'text-left p-gutter-sm rounded-sm flex gap-gutter-sm items-start cursor-pointer border',
                  activeChunkId === chunk.id
                    ? 'bg-rose-tint border-old-rose'
                    : 'border-transparent hover:bg-surface-container-low',
                ]"
                @click="handleChunkClick(chunk)"
              >
                <span
                  :class="[
                    'font-mono text-mono-sm tabular-nums shrink-0',
                    activeChunkId === chunk.id ? 'text-on-rose-tint' : 'text-primary',
                  ]"
                >
                  {{ formatTimestamp(chunk.start_time) }}
                </span>
                <span
                  :class="[
                    'font-body text-body-sm',
                    activeChunkId === chunk.id ? 'text-on-rose-tint' : 'text-on-surface-variant',
                  ]"
                >
                  {{ chunk.text }}
                </span>
              </button>
            </div>
          </div>

          <!-- Annotations Panel -->
          <div v-else class="p-gutter-md flex flex-col gap-gutter-sm">
            <input
              v-model="annotationFilter"
              type="text"
              placeholder="Filter annotations by text or author..."
              class="w-full px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded font-body text-body-sm focus:border-primary focus:outline-none"
            />

            <LoadingSpinner v-if="loadingAnnotations" label="Loading annotations..." />

            <p v-else-if="!activeVideo" class="font-body text-body-sm text-on-surface-variant">
              Select or add a video to view annotations.
            </p>

            <p v-else-if="filteredAnnotations.length === 0" class="font-body text-body-sm text-on-surface-variant">
              No annotations found for this video.
            </p>

            <div v-else class="flex flex-col gap-gutter-sm max-h-[600px] overflow-y-auto">
              <div
                v-for="ann in filteredAnnotations"
                :key="ann.id"
                class="p-gutter-sm bg-surface-container-low border border-outline-variant rounded-sm flex flex-col gap-gutter-xs"
              >
                <div class="flex flex-wrap items-center justify-between gap-gutter-xs">
                  <span class="px-gutter-xs py-gutter-xs bg-rose-tint border border-old-rose rounded-sm font-mono text-mono-sm text-on-rose-tint tabular-nums">
                    {{ formatTimestamp(ann.from_dur) }} - {{ formatTimestamp(ann.to_dur) }}
                  </span>

                  <div class="flex items-center gap-gutter-sm">
                    <span v-if="ann.author_username" class="font-mono text-mono-sm text-on-surface-variant">
                      @{{ ann.author_username }}
                    </span>
                    <button
                      type="button"
                      class="font-label text-label-sm text-primary hover:underline cursor-pointer"
                      @click="seekPlayer(ann.from_dur)"
                    >
                      Jump
                    </button>
                  </div>
                </div>

                <p class="font-body text-body-sm text-on-surface">{{ ann.text }}</p>

                <div
                  v-if="canManageAnnotation(ann)"
                  class="flex justify-end gap-gutter-xs pt-gutter-xs border-t border-outline-variant"
                >
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-surface-container-lowest text-on-surface border border-outline-variant rounded-sm font-label text-label-sm hover:bg-surface-container cursor-pointer"
                    @click="openEditAnnotationModal(ann)"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="px-gutter-sm py-gutter-xs bg-bubblegum-pink text-on-tertiary-container border border-tertiary rounded-sm font-label text-label-sm hover:bg-tertiary hover:text-on-tertiary cursor-pointer"
                    @click="deleteTarget = { type: 'annotation', item: ann }"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          </div>
        </aside>
      </section>
    </template>

    <!-- Modals -->
    <CatalogFormModal
      :open="catalogModalOpen"
      :catalog="catalog"
      :loading="savingCatalog"
      @close="catalogModalOpen = false"
      @save="handleSaveCatalog"
    />

    <VideoFormModal
      :open="videoModalOpen"
      :video="editingVideo"
      :loading="savingVideo"
      @close="videoModalOpen = false"
      @save="handleSaveVideo"
    />

    <AnnotationFormModal
      :open="annotationModalOpen"
      :annotation="editingAnnotation"
      :loading="savingAnnotation"
      @close="annotationModalOpen = false"
      @save="handleSaveAnnotation"
    />

    <TranscriptEditorModal
      :open="transcriptModalOpen"
      :video-title="activeVideo?.title ?? ''"
      :initial-raw-text="transcriptRawText"
      :saving="savingTranscript"
      :fetching="fetchingTranscript"
      @close="transcriptModalOpen = false"
      @save="handleSaveTranscript"
      @fetch-you-tube="handleFetchYouTubeTranscript"
      @clear="handleClearTranscript"
    />

    <ConfirmDeleteModal
      :open="Boolean(deleteTarget)"
      :title="
        deleteTarget?.type === 'catalog'
          ? 'Delete catalog'
          : deleteTarget?.type === 'video'
            ? 'Delete video'
            : 'Delete annotation'
      "
      :message="
        deleteTarget?.type === 'catalog'
          ? `Delete catalog '${deleteTarget.item.name}' and all its videos and annotations?`
          : deleteTarget?.type === 'video'
            ? `Delete video '${deleteTarget.item.title}' and its transcript/annotations?`
            : 'Delete this annotation?'
      "
      :loading="deleting"
      @close="deleteTarget = null"
      @confirm="handleConfirmDelete"
    />
  </div>
</template>
