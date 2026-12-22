<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  Bell,
  ChevronDown,
  ExternalLink,
  Heart,
  LogOut,
  Menu,
  Package,
  ShieldCheck,
  ShoppingBag,
  Store,
  X,
} from 'lucide-vue-next'
import NotificationBell from '@/components/NotificationBell.vue'
import { useAuthStore } from '@/stores/auth'
import { useNotificationStore } from '@/stores/notification'
import { useToastStore } from '@/stores/toast'
import { initialOf } from '@/utils/format'
import { isShowcase, REPO_URL } from '@/config'

interface NavItem {
  label: string
  to: string
  exact?: boolean
}

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const notificationStore = useNotificationStore()
const toast = useToastStore()

const menuOpen = ref(false)
const userMenuOpen = ref(false)
const userMenuRef = ref<HTMLElement | null>(null)

const localNav = computed<NavItem[]>(() => {
  const items: NavItem[] = [
    { label: '商品', to: '/market' },
    { label: '发布', to: '/products/new', exact: true },
  ]
  if (auth.isAuthenticated) {
    items.push({ label: '订单', to: '/orders' })
  }
  if (auth.isAdmin) {
    items.push({ label: '管理', to: '/admin' })
  }
  items.push(
    { label: '找货', to: '/ai/guide' },
    { label: '文案', to: '/ai/copywriting' },
    { label: '项目', to: '/projects' },
  )
  return items
})

const showcaseNav: NavItem[] = [
  { label: '首页', to: '/', exact: true },
  { label: '项目说明', to: '/projects' },
]

const navItems = computed<NavItem[]>(() => (isShowcase ? showcaseNav : localNav.value))

const avatarInitial = computed(() =>
  initialOf(auth.user?.nickname ?? auth.user?.username ?? '同学'),
)

function isActive(item: NavItem): boolean {
  if (item.exact) {
    return route.path === item.to
  }
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

function closeMenus(): void {
  menuOpen.value = false
  userMenuOpen.value = false
}

async function logout(): Promise<void> {
  auth.logout()
  notificationStore.reset()
  closeMenus()
  toast.push('已退出登录', 'info')
  if (route.meta.requiresAuth) {
    await router.push('/')
  }
}

function refreshNotifications(): void {
  if (auth.isAuthenticated) {
    void notificationStore.refreshUnread()
  } else {
    notificationStore.reset()
  }
}

function handleDocumentClick(event: MouseEvent): void {
  if (userMenuRef.value && !userMenuRef.value.contains(event.target as Node)) {
    userMenuOpen.value = false
  }
}

watch(
  () => route.fullPath,
  () => {
    closeMenus()
    refreshNotifications()
  },
)

watch(
  () => auth.isAuthenticated,
  () => refreshNotifications(),
)

onMounted(() => {
  document.addEventListener('click', handleDocumentClick)
  refreshNotifications()
})
onBeforeUnmount(() => document.removeEventListener('click', handleDocumentClick))
</script>

<template>
  <header class="site-header">
    <div class="container site-header__inner">
      <RouterLink class="brand" to="/" aria-label="校园二手交易首页" @click="closeMenus">
        <span class="brand__mark">拾</span>
        <span class="brand__name">校园二手交易</span>
      </RouterLink>

      <nav id="site-nav" class="site-nav" :class="{ 'site-nav--open': menuOpen }" aria-label="主导航">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ 'is-active': isActive(item) }"
          @click="closeMenus"
        >
          {{ item.label }}
        </RouterLink>

        <div class="site-nav__mobile">
          <template v-if="isShowcase">
            <a class="btn btn--primary btn--md" :href="REPO_URL" target="_blank" rel="noreferrer">
              在 GitHub 查看源码 <ExternalLink :size="14" />
            </a>
          </template>
          <template v-else-if="auth.isAuthenticated">
            <p class="site-nav__welcome">你好，{{ auth.user?.nickname || '同学' }}</p>
            <RouterLink class="btn btn--soft btn--md" to="/mine" @click="closeMenus">
              <Package :size="16" /> 我的发布
            </RouterLink>
            <RouterLink class="btn btn--soft btn--md" to="/orders" @click="closeMenus">
              <ShoppingBag :size="16" /> 我的订单
            </RouterLink>
            <RouterLink class="btn btn--soft btn--md" to="/sales" @click="closeMenus">
              <Store :size="16" /> 我的出售
            </RouterLink>
            <RouterLink class="btn btn--soft btn--md" to="/favorites" @click="closeMenus">
              <Heart :size="16" /> 我的收藏
            </RouterLink>
            <RouterLink class="btn btn--soft btn--md" to="/notifications" @click="closeMenus">
              <Bell :size="16" /> 通知
            </RouterLink>
            <RouterLink v-if="auth.isAdmin" class="btn btn--soft btn--md" to="/admin" @click="closeMenus">
              <ShieldCheck :size="16" /> 管理
            </RouterLink>
            <button type="button" class="btn btn--ghost btn--md" @click="logout">
              <LogOut :size="16" /> 退出登录
            </button>
          </template>
          <template v-else>
            <RouterLink class="btn btn--ghost btn--md" to="/login" @click="closeMenus">登录</RouterLink>
            <RouterLink class="btn btn--primary btn--md" to="/register" @click="closeMenus">注册</RouterLink>
          </template>
        </div>
      </nav>

      <div class="site-header__actions">
        <template v-if="!isShowcase">
          <NotificationBell
            v-if="auth.isAuthenticated"
            class="site-header__bell"
            @click="closeMenus"
          />
          <div v-if="auth.isAuthenticated" ref="userMenuRef" class="user-menu">
            <button
              type="button"
              class="user-menu__trigger"
              :aria-expanded="userMenuOpen"
              aria-haspopup="menu"
              @click="userMenuOpen = !userMenuOpen"
            >
              <span class="user-menu__avatar">{{ avatarInitial }}</span>
              <span class="user-menu__name">{{ auth.user?.nickname || '同学' }}</span>
              <ChevronDown :size="14" :class="{ 'is-rotated': userMenuOpen }" />
            </button>

            <Transition name="menu">
              <div v-if="userMenuOpen" class="user-menu__panel" role="menu">
                <div class="user-menu__head">
                  <span class="user-menu__avatar user-menu__avatar--lg">{{ avatarInitial }}</span>
                  <div class="user-menu__identity">
                    <strong>{{ auth.user?.nickname || '同学' }}</strong>
                    <small>@{{ auth.user?.username || 'user' }}</small>
                  </div>
                </div>
                <div class="user-menu__links">
                  <RouterLink to="/mine" role="menuitem" @click="closeMenus">
                    <Package :size="15" /> 我的发布
                  </RouterLink>
                  <RouterLink to="/orders" role="menuitem" @click="closeMenus">
                    <ShoppingBag :size="15" /> 我的订单
                  </RouterLink>
                  <RouterLink to="/sales" role="menuitem" @click="closeMenus">
                    <Store :size="15" /> 我的出售
                  </RouterLink>
                  <RouterLink to="/favorites" role="menuitem" @click="closeMenus">
                    <Heart :size="15" /> 我的收藏
                  </RouterLink>
                  <RouterLink to="/notifications" role="menuitem" @click="closeMenus">
                    <Bell :size="15" /> 通知
                  </RouterLink>
                  <RouterLink v-if="auth.isAdmin" to="/admin" role="menuitem" @click="closeMenus">
                    <ShieldCheck :size="15" /> 管理
                  </RouterLink>
                </div>
                <button type="button" class="user-menu__logout" role="menuitem" @click="logout">
                  <LogOut :size="15" /> 退出登录
                </button>
              </div>
            </Transition>
          </div>

          <div v-else class="site-header__auth">
            <RouterLink class="btn btn--ghost btn--sm" to="/login" @click="closeMenus">登录</RouterLink>
            <RouterLink class="btn btn--primary btn--sm" to="/register" @click="closeMenus">注册</RouterLink>
          </div>
        </template>

        <a v-else class="header-github" :href="REPO_URL" target="_blank" rel="noreferrer">
          GitHub <ExternalLink :size="13" />
        </a>

        <button
          type="button"
          class="menu-toggle"
          :aria-expanded="menuOpen"
          aria-controls="site-nav"
          aria-label="打开导航"
          @click="menuOpen = !menuOpen"
        >
          <X v-if="menuOpen" :size="20" />
          <Menu v-else :size="20" />
        </button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 50;
  border-bottom: 1px solid var(--line);
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(12px);
}

.site-header__inner {
  position: relative;
  display: flex;
  align-items: center;
  gap: 28px;
  min-height: 64px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
  color: var(--ink);
  text-decoration: none;
}

.brand__mark {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  color: #fff;
  background: var(--accent);
  font-size: 17px;
  font-weight: 600;
  line-height: 1;
}

.brand__name {
  font-size: 15px;
  font-weight: 600;
}

.site-nav {
  display: flex;
  align-self: stretch;
  align-items: stretch;
  gap: 22px;
}

.nav-link {
  position: relative;
  display: inline-flex;
  align-items: center;
  color: var(--ink-soft);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  transition: color 150ms ease;
}

.nav-link::after {
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: transparent;
  content: '';
}

.nav-link:hover {
  color: var(--ink);
}

.nav-link.is-active {
  color: var(--ink);
  font-weight: 600;
}

.nav-link.is-active::after {
  background: var(--accent);
}

.site-nav__mobile {
  display: none;
}

.site-header__actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.site-header__auth {
  display: flex;
  align-items: center;
  gap: 8px;
}

.user-menu {
  position: relative;
}

.user-menu__trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  padding: 3px 9px 3px 4px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink);
  background: var(--surface);
  cursor: pointer;
  transition:
    border-color 150ms ease,
    background-color 150ms ease;
}

.user-menu__trigger:hover {
  border-color: var(--accent);
}

.user-menu__trigger svg {
  color: var(--ink-faint);
  transition: transform 150ms ease;
}

.user-menu__trigger svg.is-rotated {
  transform: rotate(180deg);
}

.user-menu__avatar {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: var(--radius-sm);
  color: var(--accent);
  background: var(--accent-soft);
  font-size: 12px;
  font-weight: 600;
}

.user-menu__avatar--lg {
  width: 34px;
  height: 34px;
  font-size: 14px;
}

.user-menu__name {
  max-width: 96px;
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-menu__panel {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  width: 228px;
  padding: 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  box-shadow: var(--shadow-menu);
}

.user-menu__head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 7px 12px;
  border-bottom: 1px solid var(--line-soft);
}

.user-menu__identity {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.user-menu__identity strong {
  overflow: hidden;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-menu__identity small {
  overflow: hidden;
  color: var(--ink-faint);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-menu__links {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 0;
}

.user-menu__links a,
.user-menu__logout {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  padding: 8px;
  border: 0;
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  background: transparent;
  font-size: 13px;
  font-weight: 500;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
}

.user-menu__links a:hover,
.user-menu__logout:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.user-menu__logout {
  border-top: 1px solid var(--line-soft);
  border-radius: 0 0 var(--radius-sm) var(--radius-sm);
  padding-top: 11px;
}

.menu-toggle {
  display: none;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink);
  background: var(--surface);
  cursor: pointer;
}

.header-github {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--ink-soft);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
}

.header-github:hover {
  color: var(--ink);
}

.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 140ms ease,
    transform 140ms ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (max-width: 900px) {
  .site-header__inner {
    gap: 12px;
    min-height: 60px;
  }

  .site-nav {
    display: none;
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    flex-direction: column;
    align-items: stretch;
    gap: 0;
    padding: 8px;
    border: 1px solid var(--line);
    border-radius: 0 0 var(--radius-md) var(--radius-md);
    background: var(--surface);
    box-shadow: var(--shadow-menu);
  }

  .site-nav--open {
    display: flex;
  }

  .nav-link {
    min-height: 42px;
    padding: 0 10px;
  }

  .nav-link::after {
    display: none;
  }

  .nav-link.is-active {
    background: var(--accent-soft);
  }

  .site-nav__mobile {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 8px;
    padding: 12px 2px 2px;
    border-top: 1px solid var(--line-soft);
  }

  .site-nav__welcome {
    margin: 0 0 2px;
    color: var(--ink-soft);
    font-size: 13px;
  }

  .site-header__auth,
  .user-menu,
  .header-github {
    display: none;
  }

  .menu-toggle {
    display: grid;
  }
}

@media (max-width: 480px) {
  .brand__name {
    font-size: 14px;
  }

  .brand__mark {
    width: 28px;
    height: 28px;
    font-size: 16px;
  }
}
</style>
