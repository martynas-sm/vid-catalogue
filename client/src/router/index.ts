import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import AdminModerationView from '@/views/AdminModerationView.vue'
import CatalogWorkspaceView from '@/views/CatalogWorkspaceView.vue'
import MyCatalogsView from '@/views/MyCatalogsView.vue'
import PublicCatalogsView from '@/views/PublicCatalogsView.vue'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    requiresCreator?: boolean
    requiresAdmin?: boolean
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'public-catalogs',
      component: PublicCatalogsView,
    },
    {
      path: '/catalogs',
      name: 'my-catalogs',
      component: MyCatalogsView,
      meta: { requiresAuth: true, requiresCreator: true },
    },
    {
      path: '/catalogs/:catalogId',
      name: 'catalog-workspace',
      component: CatalogWorkspaceView,
    },
    {
      path: '/admin',
      name: 'admin-moderation',
      component: AdminModerationView,
      meta: { requiresAuth: true, requiresAdmin: true },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
  scrollBehavior(to) {
    if (to.hash) {
      return { el: to.hash }
    }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const { initAuth, isAuthenticated, canCreateCatalog, isAdmin } = useAuth()
  await initAuth()

  if (to.meta.requiresAuth && !isAuthenticated.value) {
    return { path: '/', hash: '#auth-panel' }
  }
  if (to.meta.requiresCreator && !canCreateCatalog.value) {
    return { path: '/' }
  }
  if (to.meta.requiresAdmin && !isAdmin.value) {
    return { path: '/' }
  }
  return true
})

export default router
