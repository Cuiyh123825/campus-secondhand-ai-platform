<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Bell, Check, CheckCheck, ChevronLeft, ChevronRight, Package } from 'lucide-vue-next'
import StatePanel from '@/components/StatePanel.vue'
import { ApiError } from '@/services/http'
import { notificationApi } from '@/services/notification'
import { useNotificationStore } from '@/stores/notification'
import { useToastStore } from '@/stores/toast'
import type { NotificationItem } from '@/types/api'
import { formatDateTime } from '@/utils/format'

const TYPE_LABELS: Record<string, string> = {
  ORDER_CREATED: '购买申请',
  ORDER_ACCEPTED: '订单确认',
  ORDER_CANCELLED: '订单取消',
  ORDER_HANDED_OVER: '订单交接',
  ORDER_COMPLETED: '交易完成',
  ORDER_ADMIN_RESOLVED: '订单处理',
  ORDER_EXPIRED: '订单过期',
}

const pageSize = 15
const notificationStore = useNotificationStore()
const toast = useToastStore()

const notifications = ref<NotificationItem[]>([])
const loading = ref(false)
const errorMessage = ref('')
const page = ref(1)
const total = ref(0)
const markingIds = ref<number[]>([])
const markingAll = ref(false)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const hasPagination = computed(() => total.value > pageSize)
const hasUnread = computed(
  () => notificationStore.unreadCount > 0 || notifications.value.some((item) => !item.read),
)

function typeLabel(type: string): string {
  return TYPE_LABELS[type] ?? '系统通知'
}

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

function isMarking(id: number): boolean {
  return markingIds.value.includes(id)
}

async function loadNotifications(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    const result = await notificationApi.list(page.value, pageSize)
    notifications.value = result.records
    total.value = result.total
    page.value = result.page
  } catch (error) {
    errorMessage.value = errorText(error, '通知加载失败，请稍后再试。')
  } finally {
    loading.value = false
  }
}

function changePage(nextPage: number): void {
  if (nextPage < 1 || nextPage > totalPages.value || nextPage === page.value || loading.value) {
    return
  }
  page.value = nextPage
  void loadNotifications()
}

async function markRead(item: NotificationItem): Promise<void> {
  if (item.read || isMarking(item.id)) {
    return
  }
  markingIds.value = [...markingIds.value, item.id]
  try {
    await notificationApi.markRead(item.id)
    item.read = true
    item.readAt = new Date().toISOString()
    await notificationStore.refreshUnread()
  } catch (error) {
    toast.push(errorText(error, '标记已读失败，请稍后再试。'), 'error')
  } finally {
    markingIds.value = markingIds.value.filter((id) => id !== item.id)
  }
}

async function markAllRead(): Promise<void> {
  if (markingAll.value || !hasUnread.value) {
    return
  }
  markingAll.value = true
  try {
    await notificationApi.markAllRead()
    const now = new Date().toISOString()
    notifications.value = notifications.value.map((item) =>
      item.read ? item : { ...item, read: true, readAt: now },
    )
    await notificationStore.refreshUnread()
    toast.push('已将全部通知标为已读。', 'success')
  } catch (error) {
    toast.push(errorText(error, '全部标记已读失败，请稍后再试。'), 'error')
  } finally {
    markingAll.value = false
  }
}

onMounted(() => {
  void loadNotifications()
  void notificationStore.refreshUnread()
})
</script>

<template>
  <section class="notifications-page container">
    <header class="notifications-page__head">
      <div>
        <p class="notifications-page__eyebrow">消息中心</p>
        <h1>通知</h1>
        <p class="notifications-page__description">
          订单状态变化和交易提醒会出现在这里。
        </p>
      </div>
      <button
        type="button"
        class="btn btn--ghost btn--sm"
        :disabled="markingAll || loading || !hasUnread"
        @click="markAllRead"
      >
        <CheckCheck :size="15" /> {{ markingAll ? '处理中…' : '全部标为已读' }}
      </button>
    </header>

    <div v-if="!loading && !errorMessage && total" class="notifications-summary">
      <span><Bell :size="14" /> 共 {{ total }} 条通知</span>
      <span v-if="notificationStore.unreadCount">
        {{ notificationStore.unreadCount }} 条未读
      </span>
    </div>

    <StatePanel
      v-if="loading && !notifications.length"
      tone="info"
      title="正在加载通知"
      description="请稍候，正在获取最新的订单提醒。"
    />

    <StatePanel
      v-else-if="errorMessage"
      tone="error"
      title="通知加载失败"
      :description="errorMessage"
      action-label="重新加载"
      @action="loadNotifications"
    />

    <StatePanel
      v-else-if="!notifications.length"
      title="暂时没有通知"
      description="当买家申请购买、卖家确认订单或订单状态发生变化时，你会在这里看到提醒。"
    />

    <template v-else>
      <div class="notification-list" :aria-busy="loading">
        <article
          v-for="item in notifications"
          :key="item.id"
          class="notification-card"
          :class="{ 'notification-card--unread': !item.read }"
        >
          <span class="notification-card__unread-dot" :aria-label="item.read ? undefined : '未读'"></span>
          <div class="notification-card__body">
            <div class="notification-card__top">
              <span class="notification-card__type">{{ typeLabel(item.type) }}</span>
              <time class="notification-card__time">{{ formatDateTime(item.createdAt) }}</time>
            </div>
            <h2>{{ item.title }}</h2>
            <p class="notification-card__content">{{ item.content }}</p>
            <div class="notification-card__actions">
              <RouterLink
                v-if="item.relatedType === 'ORDER' && item.relatedId"
                class="btn btn--primary btn--sm"
                :to="{ name: 'order-detail', params: { id: item.relatedId } }"
              >
                <Package :size="14" /> 查看订单
              </RouterLink>
              <button
                v-if="!item.read"
                type="button"
                class="btn btn--ghost btn--sm"
                :disabled="isMarking(item.id)"
                @click="markRead(item)"
              >
                <Check :size="14" /> {{ isMarking(item.id) ? '处理中…' : '标为已读' }}
              </button>
            </div>
          </div>
        </article>
      </div>

      <div v-if="hasPagination" class="notifications-pager" aria-label="通知分页">
        <button
          type="button"
          class="btn btn--ghost btn--sm"
          :disabled="page <= 1 || loading"
          @click="changePage(page - 1)"
        >
          <ChevronLeft :size="15" /> 上一页
        </button>
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button
          type="button"
          class="btn btn--ghost btn--sm"
          :disabled="page >= totalPages || loading"
          @click="changePage(page + 1)"
        >
          下一页 <ChevronRight :size="15" />
        </button>
      </div>
    </template>
  </section>
</template>

<style scoped>
.notifications-page {
  padding-top: 2rem;
  padding-bottom: 4rem;
}

.notifications-page__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
}

.notifications-page__eyebrow {
  margin: 0 0 0.25rem;
  color: var(--accent-strong);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.notifications-page__head h1 {
  margin: 0;
  font-size: clamp(1.6rem, 4vw, 2.1rem);
  line-height: 1.2;
}

.notifications-page__description {
  margin: 0.45rem 0 0;
  color: var(--ink-soft);
  font-size: 0.92rem;
  line-height: 1.7;
}

.notifications-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1.25rem;
  margin-bottom: 0.85rem;
  color: var(--ink-faint);
  font-size: 0.82rem;
}

.notifications-summary span {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.notification-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.notification-card {
  position: relative;
  display: flex;
  gap: 0.75rem;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.notification-card--unread {
  border-color: color-mix(in srgb, var(--accent) 26%, var(--line));
  background:
    linear-gradient(135deg, color-mix(in srgb, var(--accent) 7%, var(--surface)), var(--surface));
}

.notification-card__unread-dot {
  width: 8px;
  height: 8px;
  flex: 0 0 8px;
  margin-top: 0.5rem;
  border-radius: 50%;
}

.notification-card--unread .notification-card__unread-dot {
  background: var(--danger);
}

.notification-card__body {
  min-width: 0;
  flex: 1;
}

.notification-card__top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.notification-card__type {
  padding: 0.15rem 0.5rem;
  border-radius: 999px;
  background: var(--surface-muted);
  color: var(--ink-soft);
  font-size: 0.72rem;
  font-weight: 700;
}

.notification-card__time {
  color: var(--ink-faint);
  font-size: 0.75rem;
}

.notification-card h2 {
  margin: 0.5rem 0 0;
  font-size: 0.98rem;
  line-height: 1.5;
}

.notification-card__content {
  margin: 0.35rem 0 0;
  color: var(--ink-soft);
  font-size: 0.86rem;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.notification-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 0.7rem;
}

.notifications-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  margin-top: 1.5rem;
  color: var(--ink-soft);
  font-size: 0.84rem;
}
</style>
