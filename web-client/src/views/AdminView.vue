<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { Flag, History, RefreshCw, ShieldCheck, Users } from 'lucide-vue-next'
import StatePanel from '@/components/StatePanel.vue'
import { adminApi, type AdminUserItem, type AuditLogItem, type ReportAction, type ReportItem, type ReportStatus } from '@/services/admin'
import { ApiError } from '@/services/http'
import { useToastStore } from '@/stores/toast'
import { formatDateTime } from '@/utils/format'

type AdminTab = 'reports' | 'users' | 'audit'

const reportStatusLabels: Record<ReportStatus, string> = {
  OPEN: '待处理',
  RESOLVED: '已处理',
  DISMISSED: '已驳回',
}

const actionLabels: Record<string, string> = {
  REPORT_TAKE_DOWN_PRODUCT: '举报处置：下架商品',
  REPORT_DISABLE_USER: '举报处置：禁用用户',
  REPORT_DISMISS: '举报处置：驳回',
  USER_DISABLE: '禁用用户',
  USER_ENABLE: '恢复用户',
}

const toast = useToastStore()
const activeTab = ref<AdminTab>('reports')
const reportStatus = ref<ReportStatus | ''>('OPEN')
const reports = ref<ReportItem[]>([])
const reportsLoading = ref(false)
const reportsError = ref('')
const handlingId = ref<number | null>(null)
const reportNotes = ref<Record<number, string>>({})

const userKeyword = ref('')
const users = ref<AdminUserItem[]>([])
const usersLoading = ref(false)
const usersError = ref('')
const togglingId = ref<number | null>(null)

const auditLogs = ref<AuditLogItem[]>([])
const auditLoading = ref(false)
const auditError = ref('')

const reportCount = computed(() => reports.value.length)
const loaders: Record<AdminTab, () => Promise<void>> = {
  reports: loadReports,
  users: loadUsers,
  audit: loadAudit,
}

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

function reportStatusLabel(status: ReportStatus): string {
  return reportStatusLabels[status] ?? status
}

function reportTargetLabel(report: ReportItem): string {
  return report.targetType === 'PRODUCT' ? `商品 #${report.targetId}` : `用户 #${report.targetId}`
}

async function loadReports(): Promise<void> {
  reportsLoading.value = true
  reportsError.value = ''
  try {
    const result = await adminApi.listReports(reportStatus.value)
    reports.value = result.records
  } catch (error) {
    reportsError.value = errorText(error, '举报列表加载失败，请稍后重试。')
  } finally {
    reportsLoading.value = false
  }
}

async function resolveReport(report: ReportItem, action: ReportAction): Promise<void> {
  if (action === 'TAKE_DOWN_PRODUCT' && !window.confirm('确认下架该商品吗？下架后用户将无法在前台看到它。')) {
    return
  }
  if (action === 'DISABLE_USER' && !window.confirm('确认禁用该用户吗？对方将立即无法登录和使用已有登录态。')) {
    return
  }
  handlingId.value = report.id
  try {
    await adminApi.resolveReport(report.id, action, reportNotes.value[report.id]?.trim() || undefined)
    toast.push('举报已处理', 'success')
    await loadReports()
  } catch (error) {
    toast.push(errorText(error, '举报处理失败，请稍后重试。'), 'error')
  } finally {
    handlingId.value = null
  }
}

async function loadUsers(): Promise<void> {
  usersLoading.value = true
  usersError.value = ''
  try {
    const result = await adminApi.listUsers(userKeyword.value)
    users.value = result.records
  } catch (error) {
    usersError.value = errorText(error, '用户列表加载失败，请稍后重试。')
  } finally {
    usersLoading.value = false
  }
}

async function toggleUser(user: AdminUserItem): Promise<void> {
  if (!user.disabled && !window.confirm(`确认禁用用户「${user.nickname || user.username}」吗？`)) {
    return
  }
  togglingId.value = user.id
  try {
    await adminApi.setUserDisabled(user.id, !user.disabled)
    toast.push(user.disabled ? '用户已恢复' : '用户已禁用', 'success')
    await loadUsers()
  } catch (error) {
    toast.push(errorText(error, '用户状态修改失败，请稍后重试。'), 'error')
  } finally {
    togglingId.value = null
  }
}

async function loadAudit(): Promise<void> {
  auditLoading.value = true
  auditError.value = ''
  try {
    const result = await adminApi.listAuditLogs()
    auditLogs.value = result.records
  } catch (error) {
    auditError.value = errorText(error, '审计日志加载失败，请稍后重试。')
  } finally {
    auditLoading.value = false
  }
}

async function refreshCurrent(): Promise<void> {
  await loaders[activeTab.value]()
}

function changeTab(tab: AdminTab): void {
  activeTab.value = tab
}

watch(activeTab, (tab) => {
  void loaders[tab]()
})

onMounted(() => {
  void loadReports()
})
</script>

<template>
  <section class="admin-page container">
    <header class="admin-page__head">
      <div>
        <p class="admin-page__eyebrow">运营与治理</p>
        <h1>管理员工作台</h1>
        <p class="admin-page__description">
          处理商品或用户举报、禁用异常账号，并查看管理员操作留痕。
        </p>
      </div>
      <button class="btn btn--soft btn--md" type="button" :disabled="reportsLoading || usersLoading || auditLoading" @click="refreshCurrent">
        <RefreshCw :size="16" /> 刷新当前列表
      </button>
    </header>

    <nav class="admin-tabs" aria-label="管理员功能">
      <button class="admin-tab" :class="{ 'admin-tab--active': activeTab === 'reports' }" type="button" @click="changeTab('reports')">
        <Flag :size="16" /> 举报队列
      </button>
      <button class="admin-tab" :class="{ 'admin-tab--active': activeTab === 'users' }" type="button" @click="changeTab('users')">
        <Users :size="16" /> 用户管理
      </button>
      <button class="admin-tab" :class="{ 'admin-tab--active': activeTab === 'audit' }" type="button" @click="changeTab('audit')">
        <History :size="16" /> 审计日志
      </button>
    </nav>

    <section v-if="activeTab === 'reports'" class="admin-panel">
      <div class="admin-toolbar">
        <label class="admin-filter">
          <span>状态</span>
          <select v-model="reportStatus" class="input" @change="loadReports">
            <option value="">全部</option>
            <option value="OPEN">待处理</option>
            <option value="RESOLVED">已处理</option>
            <option value="DISMISSED">已驳回</option>
          </select>
        </label>
        <p class="admin-toolbar__count">共 {{ reportCount }} 条</p>
      </div>

      <StatePanel v-if="reportsLoading && !reports.length" tone="info" title="正在加载举报" description="请稍候，正在获取举报队列。" />
      <StatePanel v-else-if="reportsError" tone="error" title="举报列表加载失败" :description="reportsError" action-label="重新加载" @action="loadReports" />
      <StatePanel v-else-if="!reports.length" title="暂无举报" description="当前筛选条件下没有举报记录。" />

      <div v-else class="admin-list">
        <article v-for="report in reports" :key="report.id" class="admin-card">
          <div class="admin-card__top">
            <div>
              <p class="admin-card__id">举报 #{{ report.id }} · {{ reportTargetLabel(report) }}</p>
              <h2>{{ report.targetLabel || '目标已不可用' }}</h2>
            </div>
            <span class="admin-badge" :class="`admin-badge--${report.status.toLowerCase()}`">{{ reportStatusLabel(report.status) }}</span>
          </div>
          <p class="admin-card__reason">{{ report.reason }}</p>
          <dl class="admin-card__meta">
            <div><dt>举报人</dt><dd>{{ report.reporterNickname }}（#{{ report.reporterId }}）</dd></div>
            <div><dt>提交时间</dt><dd>{{ formatDateTime(report.createdAt) }}</dd></div>
            <div v-if="report.handledAt"><dt>处理时间</dt><dd>{{ formatDateTime(report.handledAt) }}</dd></div>
            <div v-if="report.handleNote"><dt>处理说明</dt><dd>{{ report.handleNote }}</dd></div>
          </dl>
          <div v-if="report.status === 'OPEN'" class="admin-actions">
            <input v-model="reportNotes[report.id]" class="input" maxlength="500" placeholder="处理说明（可选）" aria-label="处理说明" />
            <button class="btn btn--soft btn--sm" type="button" :disabled="handlingId === report.id" @click="resolveReport(report, 'DISMISS')">驳回</button>
            <button v-if="report.targetType === 'PRODUCT'" class="btn btn--danger-soft btn--sm" type="button" :disabled="handlingId === report.id" @click="resolveReport(report, 'TAKE_DOWN_PRODUCT')">下架商品</button>
            <button v-if="report.targetType === 'USER'" class="btn btn--danger-soft btn--sm" type="button" :disabled="handlingId === report.id" @click="resolveReport(report, 'DISABLE_USER')">禁用用户</button>
          </div>
        </article>
      </div>
    </section>

    <section v-else-if="activeTab === 'users'" class="admin-panel">
      <form class="admin-toolbar" @submit.prevent="loadUsers">
        <label class="admin-filter admin-filter--grow">
          <span>用户名或昵称</span>
          <input v-model="userKeyword" class="input" placeholder="输入关键词搜索" />
        </label>
        <button class="btn btn--soft btn--md" type="submit" :disabled="usersLoading">查询</button>
      </form>

      <StatePanel v-if="usersLoading && !users.length" tone="info" title="正在加载用户" description="请稍候，正在获取用户列表。" />
      <StatePanel v-else-if="usersError" tone="error" title="用户列表加载失败" :description="usersError" action-label="重新加载" @action="loadUsers" />
      <StatePanel v-else-if="!users.length" title="没有匹配的用户" description="换一个关键词试试。" />

      <div v-else class="admin-table-wrap">
        <table class="admin-table">
          <thead><tr><th>用户</th><th>角色</th><th>状态</th><th>注册时间</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="user in users" :key="user.id">
              <td><strong>{{ user.nickname || user.username }}</strong><span class="admin-table__sub">@{{ user.username }} · #{{ user.id }}</span></td>
              <td>{{ user.role === 'ADMIN' ? '管理员' : '用户' }}</td>
              <td><span class="admin-badge" :class="user.disabled ? 'admin-badge--resolved' : 'admin-badge--open'">{{ user.disabled ? '已禁用' : '正常' }}</span></td>
              <td>{{ formatDateTime(user.createdAt) }}</td>
              <td><button class="btn btn--soft btn--sm" type="button" :disabled="togglingId === user.id || user.role === 'ADMIN'" @click="toggleUser(user)">{{ user.disabled ? '恢复' : '禁用' }}</button></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-else class="admin-panel">
      <StatePanel v-if="auditLoading && !auditLogs.length" tone="info" title="正在加载审计日志" description="请稍候。" />
      <StatePanel v-else-if="auditError" tone="error" title="审计日志加载失败" :description="auditError" action-label="重新加载" @action="loadAudit" />
      <StatePanel v-else-if="!auditLogs.length" title="暂无审计记录" description="管理员处置操作会出现在这里。" />
      <div v-else class="admin-table-wrap">
        <table class="admin-table">
          <thead><tr><th>时间</th><th>管理员</th><th>动作</th><th>目标</th><th>说明</th></tr></thead>
          <tbody>
            <tr v-for="log in auditLogs" :key="log.id">
              <td>{{ formatDateTime(log.createdAt) }}</td>
              <td>{{ log.adminName }}（#{{ log.adminId }}）</td>
              <td>{{ actionLabels[log.action] ?? log.action }}</td>
              <td>{{ log.targetType }} #{{ log.targetId }}</td>
              <td>{{ log.detail || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>

<style scoped>
.admin-page { padding-block: 32px 64px; }
.admin-page__head { display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; margin-bottom: 24px; }
.admin-page__eyebrow { margin: 0 0 8px; font-size: 12px; letter-spacing: .16em; text-transform: uppercase; color: var(--color-muted); }
.admin-page__head h1 { margin: 0 0 8px; font-size: clamp(28px, 4vw, 42px); }
.admin-page__description { margin: 0; max-width: 680px; color: var(--color-muted); line-height: 1.7; }
.admin-tabs { display: flex; flex-wrap: wrap; gap: 8px; border-bottom: 1px solid var(--color-border); margin-bottom: 24px; }
.admin-tab { display: inline-flex; align-items: center; gap: 8px; padding: 12px 16px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--color-muted); cursor: pointer; font: inherit; }
.admin-tab--active { color: var(--color-text); border-bottom-color: var(--color-text); font-weight: 700; }
.admin-panel { display: grid; gap: 16px; }
.admin-toolbar { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin: 0; }
.admin-filter { display: grid; gap: 6px; font-size: 13px; color: var(--color-muted); }
.admin-filter--grow { flex: 1; min-width: 240px; }
.admin-toolbar__count { margin: 0; color: var(--color-muted); font-size: 14px; }
.admin-list { display: grid; gap: 14px; }
.admin-card { border: 1px solid var(--color-border); border-radius: 8px; padding: 20px; background: #fff; }
.admin-card__top { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.admin-card__id { margin: 0 0 6px; color: var(--color-muted); font-size: 13px; }
.admin-card h2 { margin: 0; font-size: 20px; }
.admin-card__reason { margin: 14px 0; line-height: 1.7; }
.admin-card__meta { display: grid; gap: 8px; margin: 0 0 14px; font-size: 13px; }
.admin-card__meta div { display: flex; gap: 8px; }
.admin-card__meta dt { color: var(--color-muted); min-width: 72px; }
.admin-card__meta dd { margin: 0; }
.admin-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.admin-actions .input { flex: 1 1 220px; }
.admin-badge { display: inline-flex; align-items: center; border: 1px solid currentColor; border-radius: 999px; padding: 3px 10px; font-size: 12px; white-space: nowrap; }
.admin-badge--open { color: #8a5a00; }
.admin-badge--resolved { color: #1f6b45; }
.admin-badge--dismissed { color: var(--color-muted); }
.admin-table-wrap { overflow-x: auto; border: 1px solid var(--color-border); border-radius: 8px; }
.admin-table { width: 100%; border-collapse: collapse; font-size: 14px; }
.admin-table th, .admin-table td { padding: 12px 14px; border-bottom: 1px solid var(--color-border); text-align: left; vertical-align: top; }
.admin-table th { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: var(--color-muted); }
.admin-table tbody tr:last-child td { border-bottom: 0; }
.admin-table__sub { display: block; margin-top: 3px; color: var(--color-muted); font-size: 12px; }
@media (max-width: 680px) {
  .admin-page__head { flex-direction: column; }
  .admin-card__top { flex-direction: column; }
}
</style>
