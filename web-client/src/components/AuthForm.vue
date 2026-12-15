<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, LockKeyhole, UserRound } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { FormErrors } from '@/utils/validation'
import { validateAuthForm, type AuthFormValues } from '@/utils/validation'

const props = defineProps<{
  mode: 'login' | 'register'
}>()

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const values = reactive<AuthFormValues>({
  username: '',
  password: '',
  nickname: '',
  confirmPassword: '',
})
const errors = reactive<FormErrors>({})
const serverError = ref('')
const submitting = ref(false)
const showPassword = ref(false)

const isRegister = computed(() => props.mode === 'register')

function redirectTarget(): string | { name: string } {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    return redirect
  }
  return { name: 'home' }
}

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

function clearError(field: keyof AuthFormValues): void {
  delete errors[field]
  serverError.value = ''
}

async function submit(): Promise<void> {
  serverError.value = ''
  Object.keys(errors).forEach((key) => delete errors[key])
  const found = validateAuthForm(values, props.mode)
  Object.assign(errors, found)
  if (Object.keys(found).length) {
    return
  }

  const username = values.username.trim()
  const password = values.password
  submitting.value = true
  try {
    if (isRegister.value) {
      await auth.register({ username, password, nickname: values.nickname.trim() })
      try {
        await auth.login({ username, password })
      } catch {
        toast.push('注册成功，请登录', 'success')
        await router.push({ name: 'login', query: route.query })
        return
      }
      toast.push('注册成功', 'success')
    } else {
      await auth.login({ username, password })
      toast.push('登录成功', 'success')
    }
    await router.push(redirectTarget())
  } catch (caught) {
    serverError.value = messageOf(caught, '提交失败，请稍后再试')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  if (auth.token && !auth.user) {
    await auth.restore()
  }
  if (auth.isAuthenticated) {
    await router.replace(redirectTarget())
  }
})
</script>

<template>
  <section class="auth-page">
    <div class="container auth-page__inner">
      <aside class="auth-aside">
        <span class="auth-aside__mark">拾</span>
        <h1>校园二手交易</h1>
        <p>发布闲置、收藏商品、留言咨询，并使用找货与文案工具。</p>
      </aside>

      <div class="auth-panel">
        <h2>{{ isRegister ? '注册账号' : '登录' }}</h2>
        <p class="auth-panel__lead">
          {{ isRegister ? '注册后即可发布闲置、收藏和留言。' : '登录后管理发布、收藏和留言。' }}
        </p>

        <form class="form-stack" novalidate @submit.prevent="submit">
          <p v-if="serverError" class="notice notice--error" role="alert">{{ serverError }}</p>

          <div v-if="isRegister" class="field">
            <label class="field__label" for="auth-nickname">昵称</label>
            <div class="input-shell">
              <UserRound :size="16" aria-hidden="true" />
              <input
                id="auth-nickname"
                v-model="values.nickname"
                class="input input-shell__input"
                type="text"
                name="nickname"
                autocomplete="nickname"
                placeholder="别人怎么称呼你"
                maxlength="50"
                :class="{ 'input--error': errors.nickname }"
                :aria-invalid="Boolean(errors.nickname)"
                @input="clearError('nickname')"
              />
            </div>
            <p v-if="errors.nickname" class="field__error">{{ errors.nickname }}</p>
          </div>

          <div class="field">
            <label class="field__label" for="auth-username">用户名</label>
            <div class="input-shell">
              <UserRound :size="16" aria-hidden="true" />
              <input
                id="auth-username"
                v-model="values.username"
                class="input input-shell__input"
                type="text"
                name="username"
                autocomplete="username"
                placeholder="字母、数字或下划线"
                :maxlength="isRegister ? 50 : undefined"
                :class="{ 'input--error': errors.username }"
                :aria-invalid="Boolean(errors.username)"
                @input="clearError('username')"
              />
            </div>
            <p v-if="errors.username" class="field__error">{{ errors.username }}</p>
          </div>

          <div class="field">
            <label class="field__label" for="auth-password">密码</label>
            <div class="input-shell">
              <LockKeyhole :size="16" aria-hidden="true" />
              <input
                id="auth-password"
                v-model="values.password"
                class="input input-shell__input input-shell__input--action"
                :type="showPassword ? 'text' : 'password'"
                name="password"
                :autocomplete="isRegister ? 'new-password' : 'current-password'"
                placeholder="6-50 位密码"
                maxlength="50"
                :class="{ 'input--error': errors.password }"
                :aria-invalid="Boolean(errors.password)"
                @input="clearError('password')"
              />
              <button
                type="button"
                class="input-shell__action"
                :aria-label="showPassword ? '隐藏密码' : '显示密码'"
                @click="showPassword = !showPassword"
              >
                <component :is="showPassword ? EyeOff : Eye" :size="16" />
              </button>
            </div>
            <p v-if="errors.password" class="field__error">{{ errors.password }}</p>
          </div>

          <div v-if="isRegister" class="field">
            <label class="field__label" for="auth-confirm">确认密码</label>
            <div class="input-shell">
              <LockKeyhole :size="16" aria-hidden="true" />
              <input
                id="auth-confirm"
                v-model="values.confirmPassword"
                class="input input-shell__input"
                :type="showPassword ? 'text' : 'password'"
                name="confirmPassword"
                autocomplete="new-password"
                placeholder="再输一次密码"
                maxlength="50"
                :class="{ 'input--error': errors.confirmPassword }"
                :aria-invalid="Boolean(errors.confirmPassword)"
                @input="clearError('confirmPassword')"
              />
            </div>
            <p v-if="errors.confirmPassword" class="field__error">{{ errors.confirmPassword }}</p>
          </div>

          <button class="btn btn--primary btn--lg btn--block" type="submit" :disabled="submitting">
            {{ submitting ? '请稍候…' : isRegister ? '注册并登录' : '登录' }}
            <ArrowRight v-if="!submitting" :size="16" />
          </button>
        </form>

        <p class="auth-panel__switch">
          {{ isRegister ? '已经有账号了？' : '还没有账号？' }}
          <RouterLink :to="isRegister ? { name: 'login', query: route.query } : { name: 'register', query: route.query }">
            {{ isRegister ? '直接登录' : '注册一个账号' }}
          </RouterLink>
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.auth-page {
  padding: 48px 0 64px;
}

.auth-page__inner {
  display: grid;
  grid-template-columns: 0.88fr 1.12fr;
  max-width: 960px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.auth-aside {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: 42px 38px;
  color: #fff;
  background: var(--accent);
}

.auth-aside__mark {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  background: rgba(255, 255, 255, 0.14);
  font-size: 20px;
  font-weight: 600;
  line-height: 1;
}

.auth-aside h1 {
  margin: 36px 0 14px;
  color: #fff;
  font-size: 28px;
  font-weight: 600;
}

.auth-aside p {
  max-width: 300px;
  margin: 0;
  color: rgba(255, 255, 255, 0.78);
  font-size: 14px;
  line-height: 1.8;
}

.auth-panel {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 42px 46px;
}

.auth-panel h2 {
  margin: 0 0 7px;
  font-size: 28px;
  font-weight: 600;
}

.auth-panel__lead {
  margin: 0 0 24px;
  color: var(--ink-soft);
  font-size: 14px;
}

.input-shell {
  position: relative;
}

.input-shell > svg {
  position: absolute;
  top: 50%;
  left: 12px;
  color: var(--ink-faint);
  transform: translateY(-50%);
  pointer-events: none;
}

.input-shell__input {
  padding-left: 38px;
}

.input-shell__input--action {
  padding-right: 40px;
}

.input-shell__action {
  position: absolute;
  top: 50%;
  right: 6px;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border: 0;
  border-radius: var(--radius-sm);
  color: var(--ink-faint);
  background: transparent;
  cursor: pointer;
  transform: translateY(-50%);
}

.input-shell__action:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.auth-panel__switch {
  margin: 22px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  text-align: center;
}

.auth-panel__switch a {
  margin-left: 4px;
  color: var(--accent);
  font-weight: 500;
}

@media (max-width: 760px) {
  .auth-page__inner {
    grid-template-columns: 1fr;
  }

  .auth-aside {
    align-items: center;
    flex-direction: row;
    gap: 12px;
    padding: 20px 24px;
  }

  .auth-aside__mark {
    width: 30px;
    height: 30px;
    font-size: 17px;
  }

  .auth-aside h1 {
    margin: 0;
    font-size: 19px;
  }

  .auth-aside p {
    display: none;
  }

  .auth-panel {
    padding: 32px 28px 36px;
  }
}

@media (max-width: 480px) {
  .auth-page {
    padding-top: 24px;
  }

  .auth-panel {
    padding: 26px 20px 30px;
  }

  .auth-panel h2 {
    font-size: 25px;
  }
}
</style>
