<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, LockKeyhole, ShieldCheck, UserRound } from 'lucide-vue-next'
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
        toast.push('注册成功，请手动登录', 'success')
        await router.push({ name: 'login' })
        return
      }
      toast.push('欢迎加入，闲置从今天开始流动', 'success')
    } else {
      await auth.login({ username, password })
      toast.push(`欢迎回来，${auth.user?.nickname ?? username}`, 'success')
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
      <aside class="auth-visual">
        <div class="auth-visual__mark">
          <span class="auth-visual__ring">C</span>
          <span class="auth-visual__ring auth-visual__ring--amber">F</span>
        </div>
        <p class="eyebrow">CAMPUS FINDS</p>
        <h1>
          闲置会离开，<br />
          <em>故事继续。</em>
        </h1>
        <p>
          一个账号，连接发布、收藏、留言与 AI 导购。把校园里暂时用不上的东西，交给下一位正好需要它的同学。
        </p>
        <ul class="auth-visual__points">
          <li><ShieldCheck :size="15" /> JWT 无状态登录，身份校验简洁可靠</li>
          <li><ShieldCheck :size="15" /> 登录后即可收藏、留言与发布闲置</li>
          <li><ShieldCheck :size="15" /> 所有接口响应统一、错误信息可读</li>
        </ul>
      </aside>

      <div class="auth-card">
        <p class="eyebrow">{{ isRegister ? 'CREATE ACCOUNT' : 'WELCOME BACK' }}</p>
        <h2>{{ isRegister ? '加入校园市集' : '欢迎回来' }}</h2>
        <p class="auth-card__lead">
          {{
            isRegister
              ? '用几秒钟建一个账号，下一件闲置就从这里开始。'
              : '登录后继续你上次的浏览、收藏与留言。'
          }}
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
            <ArrowRight v-if="!submitting" :size="17" />
          </button>
        </form>

        <p class="auth-card__switch">
          {{ isRegister ? '已经有账号了？' : '第一次来？' }}
          <RouterLink :to="isRegister ? { name: 'login', query: route.query } : { name: 'register', query: route.query }">
            {{ isRegister ? '直接登录' : '创建一个账号' }}
          </RouterLink>
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.auth-page {
  padding: 46px 0 62px;
}

.auth-page__inner {
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  align-items: stretch;
  max-width: 980px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-lg);
}

.auth-visual {
  position: relative;
  overflow: hidden;
  padding: 42px 37px;
  color: #f4eedf;
  background:
    radial-gradient(circle at 85% 12%, rgba(200, 154, 78, 0.26), transparent 35%),
    linear-gradient(145deg, #213c30, #172a21);
}

.auth-visual::after {
  position: absolute;
  right: -70px;
  bottom: -80px;
  width: 260px;
  height: 260px;
  border: 1px solid rgba(228, 195, 141, 0.24);
  border-radius: 50%;
  content: '';
}

.auth-visual__mark {
  display: flex;
  margin-bottom: 47px;
}

.auth-visual__ring {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid rgba(244, 238, 223, 0.4);
  border-radius: 50%;
  color: #e4c38d;
  font-family: var(--font-display);
  font-size: 18px;
}

.auth-visual__ring--amber {
  margin-left: -8px;
  color: #1f3428;
  background: #e4c38d;
}

.auth-visual .eyebrow {
  color: #e4c38d;
}

.auth-visual h1 {
  margin: 13px 0 17px;
  font-family: var(--font-display);
  font-size: clamp(35px, 4vw, 48px);
  letter-spacing: -0.04em;
  line-height: 1.14;
}

.auth-visual h1 em {
  color: #e4c38d;
  font-style: normal;
}

.auth-visual > p:not(.eyebrow) {
  max-width: 360px;
  margin: 0 0 31px;
  color: rgba(244, 238, 223, 0.65);
  font-size: 12px;
  line-height: 1.9;
}

.auth-visual__points {
  display: flex;
  flex-direction: column;
  gap: 11px;
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgba(244, 238, 223, 0.72);
  font-size: 11px;
}

.auth-visual__points li {
  display: flex;
  align-items: center;
  gap: 9px;
}

.auth-visual__points svg {
  flex-shrink: 0;
  color: #e4c38d;
}

.auth-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 42px 46px;
}

.auth-card h2 {
  margin: 10px 0 7px;
  font-family: var(--font-display);
  font-size: 33px;
  letter-spacing: -0.03em;
  line-height: 1.2;
}

.auth-card__lead {
  margin: 0 0 22px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.8;
}

.input-shell {
  position: relative;
}

.input-shell > svg {
  position: absolute;
  top: 50%;
  left: 13px;
  color: var(--ink-faint);
  transform: translateY(-50%);
  pointer-events: none;
}

.input-shell__input {
  padding-left: 38px;
}

.input-shell__input--action {
  padding-right: 41px;
}

.input-shell__action {
  position: absolute;
  top: 50%;
  right: 8px;
  display: grid;
  place-items: center;
  width: 29px;
  height: 29px;
  border: 0;
  border-radius: 50%;
  color: var(--ink-faint);
  background: transparent;
  cursor: pointer;
  transform: translateY(-50%);
}

.input-shell__action:hover {
  color: var(--green);
  background: var(--green-soft);
}

.auth-card__switch {
  margin: 21px 0 0;
  color: var(--ink-soft);
  font-size: 12px;
  text-align: center;
}

.auth-card__switch a {
  margin-left: 4px;
  font-weight: 700;
  text-underline-offset: 3px;
}

@media (max-width: 800px) {
  .auth-page__inner {
    grid-template-columns: 1fr;
  }

  .auth-visual {
    padding: 30px 29px;
  }

  .auth-visual__mark {
    margin-bottom: 25px;
  }

  .auth-visual__points {
    display: none;
  }

  .auth-visual > p:not(.eyebrow) {
    margin-bottom: 0;
  }

  .auth-card {
    padding: 32px 29px 36px;
  }
}

@media (max-width: 480px) {
  .auth-page {
    padding-top: 22px;
  }

  .auth-card {
    padding: 27px 21px 31px;
  }
}
</style>
