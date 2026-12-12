<script setup lang="ts">
import { ref } from 'vue'
import AppFooter from '@/components/AppFooter.vue'
import AppHeader from '@/components/AppHeader.vue'
import Security2FAModal from '@/components/Security2FAModal.vue'
import ToastContainer from '@/components/ToastContainer.vue'

const securityModalOpen = ref(false)
</script>

<template>
  <div class="min-h-screen flex flex-col bg-surface text-on-surface">
    <AppHeader @open-security="securityModalOpen = true" />

    <main class="cn-main-content flex-1 max-w-6xl w-full mx-auto cn-page-container px-page-margin py-gutter-lg">
      <RouterView @open-security="securityModalOpen = true" />
    </main>

    <AppFooter />
    <Security2FAModal :open="securityModalOpen" @close="securityModalOpen = false" />
    <ToastContainer />
  </div>
</template>
