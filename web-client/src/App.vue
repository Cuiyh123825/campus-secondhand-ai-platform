<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import AppFooter from '@/components/AppFooter.vue'
import ToastHost from '@/components/ToastHost.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { AUTH_EXPIRED_EVENT } from '@/services/token'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

async function handleAuthExpired(): Promise<void> {
  if (!auth.token) {
    return
  }
  auth.logout()
  toast.push('登录状态已失效，请重新登录', 'info')
  if (route.meta.requiresAuth) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
  }
}

onMounted(() => window.addEventListener(AUTH_EXPIRED_EVENT, handleAuthExpired))
onBeforeUnmount(() => window.removeEventListener(AUTH_EXPIRED_EVENT, handleAuthExpired))
</script>

<template>
  <div class="app-shell">
    <AppHeader />
    <main class="app-main">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" :key="route.fullPath" />
        </Transition>
      </RouterView>
    </main>
    <AppFooter />
    <ToastHost />
  </div>
</template>
