<script setup lang="ts">
import { useAuth } from '@/composables/useAuth'

const { canCreateCatalog, isAdmin } = useAuth()
</script>

<template>
  <footer class="cn-footer-bar mt-auto">
    <div class="cn-page-container max-w-6xl mx-auto px-page-margin py-gutter-md flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex flex-wrap items-center gap-gutter-md">
        <span class="font-title text-label-lg text-on-surface">
          ClipNote — YouTube Video Catalog &amp; Transcript Search
        </span>
        <nav aria-label="Footer navigation" class="flex items-center gap-gutter-md">
          <RouterLink to="/" class="font-label text-label-sm text-primary hover:underline">
            Public catalogs
          </RouterLink>
          <RouterLink
            v-if="canCreateCatalog"
            to="/catalogs"
            class="font-label text-label-sm text-primary hover:underline"
          >
            My catalogs
          </RouterLink>
          <RouterLink
            v-if="isAdmin"
            to="/admin"
            class="font-label text-label-sm text-primary hover:underline"
          >
            Admin
          </RouterLink>
        </nav>
      </div>
      <span class="font-mono text-mono-sm text-on-surface-variant">
        Vue 3 + FastAPI + pgvector
      </span>
    </div>
  </footer>
</template>
