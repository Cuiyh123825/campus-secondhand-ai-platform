<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  ChevronDown,
  ExternalLink,
  Heart,
  LogOut,
  Menu,
  Package,
  X,
} from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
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
const toast = useToastStore()

const menuOpen = ref(false)
const userMenuOpen = ref(false)
const userMenuRef = ref<HTMLElement | null>(null)

const localNav: NavItem[] = [
  { label: '逛闲置', to: '/market' },
  { label: '发布闲置', to: '/products/new', exact: true },
  { label: 'AI 导购', to: '/ai/guide' },
  { label: '文案助手', to: '/ai/copywriting' },
  { label: '项目总览', to: '/projects' },
]

const showcaseNav: NavItem[] = [
  { label: '展示台', to: '/', exact: true },
  { label: '项目总览', to: '/projects' },
]

const navItems = computed(() => (isShowcase ? showcaseNav : localNav))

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
  closeMenus()
  toast.push('已退出登录', 'info')
  if (route.meta.requiresAuth) {
    await router.push('/')
  }
}

function handleDocumentClick(event: MouseEvent): void {
  if (userMenuRef.value && !userMenuRef.value.contains(event.target as Node)) {
    userMenuOpen.value = false
  }
}

watch(
  () => route.fullPath,
  () => closeMenus(),
)

onMounted(() => document.addEventListener('click', handleDocumentClick))
onBeforeUnmount(() => document.removeEventListener('click', handleDocumentClick))
</script>

<template>
  <header class="site-header">
    <div class="container site-header__inner">
      <RouterLink class="brand" to="/" aria-label="校园二手闲置首页" @click="closeMenus">
        <span class="brand__mark">拾</span>
        <span class="brand__copy">
          <span class="brand__name">校园二手闲置</span>
          <span class="brand__tag">{{ isShowcase ? '工程作品展示' : 'CAMPUS MARKET' }}</span>
        </span>
        <span v-if="isShowcase" class="brand__badge">SHOWCASE</span>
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
              在 GitHub 查看源码 <ExternalLink :size="15" />
            </a>
          </template>
          <template v-else-if="auth.isAuthenticated">
            <p class="site-nav__welcome">你好，{{ auth.user?.nickname || '同学' }}</p>
            <RouterLink class="btn btn--soft btn--md" to="/mine" @click="closeMenus">
              <Package :size="16" /> 我的发布
            </RouterLink>
            <RouterLink class="btn btn--soft btn--md" to="/favorites" @click="closeMenus">
              <Heart :size="16" /> 我的收藏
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
              <ChevronDown :size="15" :class="{ 'is-rotated': userMenuOpen }" />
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
                  <RouterLink to="/favorites" role="menuitem" @click="closeMenus">
                    <Heart :size="15" /> 我的收藏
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

        <a v-else class="header-github btn btn--ghost btn--sm" :href="REPO_URL" target="_blank" rel="noreferrer">
          GitHub <ExternalLink :size="14" />
        </a>

        <button
          type="button"
          class="menu-toggle"
          :aria-expanded="menuOpen"
          aria-controls="site-nav"
          aria-label="打开导航"
          @click="menuOpen = !menuOpen"
        >
          <X v-if="menuOpen" :size="22" />
          <Menu v-else :size="22" />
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
  background: rgba(245, 241, 231, 0.86);
  backdrop-filter: blur(18px);
}

.site-header__inner {
  position: relative;
  display: flex;
  align-items: center;
  gap: 24px;
  min-height: 72px;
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
  width: 39px;
  height: 39px;
  border-radius: 13px;
  color: #f8f2e5;
  background:
    radial-gradient(circle at 30% 20%, rgba(240, 205, 139, 0.8), transparent 35%),
    linear-gradient(145deg, #2a6b4e, #1d3f31);
  box-shadow: 0 6px 14px rgba(30, 65, 49, 0.24);
  font-family: var(--font-display);
  font-size: 22px;
  line-height: 1;
}

.brand__copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.15;
}

.brand__name {
  font-family: var(--font-display);
  font-size: 18px;
  letter-spacing: 0.01em;
}

.brand__tag {
  color: var(--ink-faint);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.brand__badge {
  padding: 3px 7px;
  border: 1px solid var(--amber);
  border-radius: 999px;
  color: var(--amber-deep);
  font-size: 8px;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.site-nav {
  display: flex;
  align-items: center;
  gap: 3px;
}

.nav-link {
  position: relative;
  padding: 8px 12px;
  border-radius: 999px;
  color: var(--ink-soft);
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  transition:
    color 160ms ease,
    background 160ms ease;
}

.nav-link:hover {
  color: var(--ink);
  background: rgba(31, 43, 36, 0.05);
}

.nav-link.is-active {
  color: var(--green);
  background: var(--green-soft);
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
  padding: 5px 10px 5px 6px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--ink);
  background: var(--surface-translucent);
  cursor: pointer;
  transition:
    border-color 160ms ease,
    background 160ms ease;
}

.user-menu__trigger:hover {
  border-color: rgba(36, 92, 67, 0.35);
  background: var(--surface);
}

.user-menu__trigger svg {
  color: var(--ink-faint);
  transition: transform 160ms ease;
}

.user-menu__trigger svg.is-rotated {
  transform: rotate(180deg);
}

.user-menu__avatar {
  display: grid;
  place-items: center;
  width: 29px;
  height: 29px;
  border-radius: 50%;
  color: #f9f4e8;
  background: linear-gradient(145deg, #3e7c5f, #274a39);
  font-size: 12px;
  font-weight: 700;
}

.user-menu__avatar--lg {
  width: 38px;
  height: 38px;
  font-size: 15px;
}

.user-menu__name {
  max-width: 90px;
  overflow: hidden;
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-menu__panel {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  width: 232px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-md);
}

.user-menu__head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 5px 7px 12px;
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
  font-size: 11px;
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
  padding: 9px 9px;
  border: 0;
  border-radius: 9px;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  font-weight: 600;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
}

.user-menu__links a:hover,
.user-menu__logout:hover {
  color: var(--green);
  background: var(--green-soft);
}

.user-menu__logout {
  border-top: 1px solid var(--line-soft);
  border-radius: 0 0 9px 9px;
  padding-top: 11px;
  color: var(--ink-soft);
}

.menu-toggle {
  display: none;
  place-items: center;
  width: 39px;
  height: 39px;
  border: 1px solid var(--line);
  border-radius: 12px;
  color: var(--ink);
  background: var(--surface-translucent);
  cursor: pointer;
}

.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 150ms ease,
    transform 150ms ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-5px);
}

@media (max-width: 900px) {
  .site-header__inner {
    gap: 12px;
    min-height: 64px;
  }

  .brand__tag {
    display: none;
  }

  .site-nav {
    display: none;
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    flex-direction: column;
    align-items: stretch;
    gap: 5px;
    padding: 13px;
    border: 1px solid var(--line);
    border-radius: 0 0 18px 18px;
    background: var(--surface);
    box-shadow: var(--shadow-md);
  }

  .site-nav--open {
    display: flex;
  }

  .nav-link {
    padding: 11px 13px;
    border-radius: 10px;
  }

  .site-nav__mobile {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 8px;
    padding-top: 13px;
    border-top: 1px solid var(--line-soft);
  }

  .site-nav__mobile .btn {
    justify-content: center;
  }

  .site-nav__welcome {
    margin: 0 0 3px;
    color: var(--ink-soft);
    font-size: 12px;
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
  .brand__badge {
    display: none;
  }

  .brand__name {
    font-size: 16px;
  }

  .brand__mark {
    width: 35px;
    height: 35px;
    font-size: 20px;
  }
}
</style>
