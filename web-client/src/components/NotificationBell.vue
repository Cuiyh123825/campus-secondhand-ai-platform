<script setup lang="ts">
import { computed } from 'vue'
import { Bell } from 'lucide-vue-next'
import { useNotificationStore } from '@/stores/notification'

const notificationStore = useNotificationStore()
const unreadCount = computed(() => notificationStore.unreadCount)
const displayCount = computed(() => (unreadCount.value > 99 ? '99+' : String(unreadCount.value)))
const label = computed(() =>
  unreadCount.value > 0
    ? `通知，${unreadCount.value} 条未读`
    : '通知，没有未读消息',
)
</script>

<template>
  <RouterLink
    class="notification-bell"
    :to="{ name: 'notifications' }"
    :aria-label="label"
    :title="label"
  >
    <Bell :size="18" aria-hidden="true" />
    <span v-if="unreadCount > 0" class="notification-bell__badge">{{ displayCount }}</span>
  </RouterLink>
</template>

<style scoped>
.notification-bell {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--ink-soft);
  background: var(--surface);
  transition:
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease;
}

.notification-bell:hover {
  color: var(--accent-strong);
  border-color: color-mix(in srgb, var(--accent) 32%, var(--line));
  background: var(--accent-soft);
}

.notification-bell__badge {
  position: absolute;
  top: -0.35rem;
  right: -0.35rem;
  min-width: 1.15rem;
  height: 1.15rem;
  padding: 0 0.24rem;
  border: 2px solid var(--surface);
  border-radius: 999px;
  background: var(--danger);
  color: #fff;
  font-size: 0.64rem;
  font-weight: 800;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
</style>
