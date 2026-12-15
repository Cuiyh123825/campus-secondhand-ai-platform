<script setup lang="ts">
import { nextTick, onBeforeUnmount, reactive, ref } from 'vue'
import {
  ArrowRight,
  Bot,
  Plus,
  Send,
  ShoppingBag,
  Sparkles,
  Square,
  UserRound,
} from 'lucide-vue-next'
import ServiceStatus from '@/components/ServiceStatus.vue'
import { aiApi } from '@/services/ai'
import type { GuideProduct } from '@/types/api'
import { conditionLabel, formatPrice } from '@/utils/format'
import { validateGuideQuestion } from '@/utils/validation'

interface GuideTurn {
  id: number
  question: string
  answer: string
  products: GuideProduct[]
  degraded: boolean
  error: string
  stopped: boolean
  streaming: boolean
  finishReason: string
}

const prompts = [
  '500 元以内的九成新自行车',
  '有没有适合宿舍的书桌台灯？预算 80 元',
  '想找考研英语资料，预算 100 元以内',
  '毕业季想收个收纳箱，50 元以内',
]

const turns = ref<GuideTurn[]>([])
const question = ref('')
const inputError = ref('')
const conversationId = ref<string | null>(null)
const streaming = ref(false)
const chatRef = ref<HTMLElement | null>(null)

let nextTurnId = 1
let activeController: AbortController | null = null

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

function scrollToBottom(): void {
  void nextTick(() => {
    const element = chatRef.value
    if (element) {
      element.scrollTop = element.scrollHeight
    }
  })
}

function usePrompt(prompt: string): void {
  if (streaming.value) {
    return
  }
  question.value = prompt
  inputError.value = ''
  void send()
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    void send()
  }
}

function stopGeneration(): void {
  activeController?.abort()
}

function newConversation(): void {
  if (streaming.value) {
    return
  }
  turns.value = []
  conversationId.value = null
  question.value = ''
  inputError.value = ''
}

async function send(): Promise<void> {
  if (streaming.value) {
    return
  }
  const text = question.value.trim()
  const problem = validateGuideQuestion(text)
  if (problem) {
    inputError.value = problem
    return
  }
  inputError.value = ''

  const live = reactive<GuideTurn>({
    id: nextTurnId++,
    question: text,
    answer: '',
    products: [],
    degraded: false,
    error: '',
    stopped: false,
    streaming: true,
    finishReason: '',
  })
  turns.value.push(live)
  question.value = ''

  const controller = new AbortController()
  activeController = controller
  streaming.value = true
  scrollToBottom()

  try {
    await aiApi.streamGuide(
      {
        question: text,
        conversationId: conversationId.value || undefined,
      },
      {
        onMeta(payload) {
          live.products = payload.products
          live.degraded = payload.degraded
          conversationId.value = payload.conversationId
          scrollToBottom()
        },
        onDelta(delta) {
          live.answer += delta
          scrollToBottom()
        },
        onFallback(payload) {
          live.answer = payload.message
          live.products = payload.products
          live.degraded = true
          scrollToBottom()
        },
        onError(message) {
          live.error = message
          scrollToBottom()
        },
        onDone(payload) {
          conversationId.value = payload.conversationId
          live.finishReason = payload.finishReason
          scrollToBottom()
        },
      },
      controller.signal,
    )

    if (!live.answer.trim() && !live.error && !live.stopped) {
      live.error = '回答结束，但没有收到内容，请再试一次。'
    }
  } catch (caught) {
    const aborted =
      controller.signal.aborted ||
      (caught as { name?: string } | null)?.name === 'AbortError'
    if (aborted) {
      live.stopped = true
    } else {
      live.error = messageOf(caught, 'AI 导购暂时没有响应，请稍后再试')
    }
  } finally {
    live.streaming = false
    live.stopped = live.stopped || controller.signal.aborted
    streaming.value = false
    if (activeController === controller) {
      activeController = null
    }
    scrollToBottom()
  }
}

onBeforeUnmount(() => {
  activeController?.abort()
})
</script>

<template>
  <div class="guide-page">
    <section class="guide-hero">
      <div class="container guide-hero__inner">
        <div>
          <p class="eyebrow">AI SHOPPING GUIDE · SSE STREAM</p>
          <h1>先说说，<br /><em>你想找什么。</em></h1>
          <p class="guide-hero__lead">
            用一句话描述预算、用途和成色。导购会先在在售商品里检索，再把摘要交给模型，一边思考一边把结果流式地交给你。
          </p>
          <div class="guide-hero__meta">
            <ServiceStatus />
            <span class="chip">只推荐在售商品</span>
            <span class="chip">会记住最近几轮追问</span>
          </div>
        </div>
        <div class="guide-hero__art" aria-hidden="true">
          <div class="guide-art__circle"></div>
          <div class="guide-art__bubble guide-art__bubble--user">预算 500，想找辆自行车</div>
          <div class="guide-art__bubble guide-art__bubble--ai">
            <span class="guide-art__dot"></span>
            在售的九成新自行车里，有两辆比较合适…
          </div>
          <div class="guide-art__tag"><Sparkles :size="12" /> 正在检索在售商品</div>
        </div>
      </div>
    </section>

    <section class="guide-body">
      <div class="container guide-layout">
        <section class="guide-panel card">
          <header class="guide-panel__bar">
            <div class="guide-panel__title">
              <span class="guide-panel__mark"><Sparkles :size="15" /></span>
              <div>
                <strong>AI 导购</strong>
                <span v-if="conversationId" class="guide-panel__session">会话已连接</span>
                <span v-else class="guide-panel__session">等待提问</span>
              </div>
            </div>
            <button
              type="button"
              class="btn btn--ghost btn--sm"
              :disabled="streaming || !turns.length"
              @click="newConversation"
            >
              <Plus :size="14" /> 新对话
            </button>
          </header>

          <div ref="chatRef" class="guide-chat" role="log" aria-label="AI 导购对话">
            <div v-if="!turns.length" class="guide-empty">
              <div class="guide-empty__icon"><ShoppingBag :size="29" /></div>
              <h2>把需求说得具体一点</h2>
              <p>预算、用途、成色或关键词都可以。试试下面的问法，或者直接写下你自己的问题。</p>
              <div class="guide-suggestions">
                <button
                  v-for="prompt in prompts"
                  :key="prompt"
                  type="button"
                  class="guide-suggestion"
                  @click="usePrompt(prompt)"
                >
                  <span>{{ prompt }}</span>
                  <ArrowRight :size="14" />
                </button>
              </div>
            </div>

            <template v-else>
              <article
                v-for="turn in turns"
                :key="turn.id"
                class="guide-turn"
                :class="turn.streaming ? 'guide-turn--streaming' : ''"
              >
                <div class="guide-turn__user">
                  <div class="guide-avatar guide-avatar--user"><UserRound :size="15" /></div>
                  <div class="guide-bubble guide-bubble--user">{{ turn.question }}</div>
                </div>

                <div class="guide-turn__assistant">
                  <div class="guide-avatar guide-avatar--ai"><Bot :size="16" /></div>
                  <div class="guide-answer-wrap">
                    <div class="guide-bubble guide-bubble--ai">
                      <p v-if="turn.answer" class="guide-answer">{{ turn.answer }}</p>
                      <div v-else-if="turn.streaming" class="guide-typing" aria-label="正在生成回答">
                        <span></span><span></span><span></span>
                      </div>

                      <p v-if="turn.error" class="notice notice--error">{{ turn.error }}</p>
                      <p v-else-if="turn.stopped" class="notice notice--amber">
                        已停止本次回答，保留已经生成的内容。
                      </p>
                      <p v-else-if="turn.degraded" class="notice notice--amber">
                        本次回答可能使用了降级策略（在售样本不足或模型暂不可用），请以实际商品信息为准。
                      </p>
                    </div>

                    <div v-if="turn.products.length" class="guide-products">
                      <p class="guide-products__label">相关信息中的在售商品</p>
                      <div class="guide-products__grid">
                        <RouterLink
                          v-for="product in turn.products"
                          :key="product.id"
                          class="guide-product"
                          :to="{ name: 'product-detail', params: { id: product.id } }"
                        >
                          <strong>{{ product.title }}</strong>
                          <span>{{ conditionLabel(product.condition) }} · {{ product.categoryName }}</span>
                          <em>{{ formatPrice(product.price) }}</em>
                        </RouterLink>
                      </div>
                      <RouterLink :to="{ name: 'market' }" class="guide-products__more">
                        去校园市集继续看看 <ArrowRight :size="13" />
                      </RouterLink>
                    </div>
                  </div>
                </div>
              </article>
            </template>
          </div>

          <form class="guide-composer" novalidate @submit.prevent="send">
            <label class="sr-only" for="guide-question">向 AI 导购提问</label>
            <textarea
              id="guide-question"
              v-model="question"
              class="guide-input"
              rows="2"
              maxlength="500"
              placeholder="例如：500 元以内九成新自行车，最好在学校附近…"
              :disabled="streaming"
              :aria-invalid="Boolean(inputError)"
              @input="inputError = ''"
              @keydown="onKeydown"
            ></textarea>
            <div class="guide-composer__foot">
              <div>
                <p v-if="inputError" class="field__error">{{ inputError }}</p>
                <p class="guide-composer__hint">Enter 发送 · Shift + Enter 换行</p>
              </div>
              <span class="guide-composer__count">{{ question.length }} / 500</span>
              <button
                v-if="streaming"
                type="button"
                class="guide-send guide-send--stop"
                aria-label="停止生成"
                title="停止生成"
                @click="stopGeneration"
              >
                <Square :size="14" />
              </button>
              <button
                v-else
                type="submit"
                class="guide-send"
                :disabled="!question.trim()"
                aria-label="发送问题"
                title="发送"
              >
                <Send :size="16" />
              </button>
            </div>
          </form>
        </section>

        <aside class="guide-aside">
          <div class="guide-aside-card card">
            <p class="eyebrow">HOW TO ASK</p>
            <h2>问题越具体，回答越有用</h2>
            <ul>
              <li><strong>预算</strong> 给出范围，例如“300 到 500 元”。</li>
              <li><strong>用途</strong> 说明场景，例如“宿舍学习桌”“校园代步”。</li>
              <li><strong>成色</strong> 九成新、全新或有使用痕迹都可以直接说。</li>
              <li><strong>关键词</strong> 物品名越明确，检索越稳定。</li>
            </ul>
          </div>

          <div class="guide-aside-card card">
            <p class="eyebrow">HOW IT WORKS</p>
            <h2>它不会凭空推荐商品</h2>
            <ol>
              <li>从 MySQL 的在售商品中按条件检索。</li>
              <li>把匹配到的商品摘要拼进 Prompt。</li>
              <li>由 DeepSeek 流式生成推荐与理由。</li>
            </ol>
            <p class="guide-aside-note">
              若样本不足或模型暂时不可用，会显示降级提示；商品信息仍以详情页为准。
            </p>
          </div>

          <div class="guide-aside-foot">
            <Sparkles :size="13" />
            <span>当前上下文会保留在本次会话中，开始新对话会清除它。</span>
          </div>
        </aside>
      </div>
    </section>
  </div>
</template>

<style scoped>
.guide-page {
  padding-bottom: 55px;
}

.guide-hero {
  padding: 50px 0 38px;
}

.guide-hero__inner {
  display: grid;
  grid-template-columns: 1.08fr 0.92fr;
  align-items: center;
  gap: 42px;
}

.guide-hero h1 {
  margin: 14px 0 18px;
  font-family: var(--font-display);
  font-size: clamp(40px, 5.5vw, 69px);
  line-height: 1.08;
  letter-spacing: -0.045em;
}

.guide-hero h1 em {
  color: var(--green);
  font-style: normal;
  background: linear-gradient(transparent 76%, rgba(200, 154, 78, 0.34) 76%);
}

.guide-hero__lead {
  max-width: 575px;
  margin: 0 0 22px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.guide-hero__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
}

.guide-hero__art {
  position: relative;
  min-height: 286px;
}

.guide-art__circle {
  position: absolute;
  inset: 5px 22px 12px 65px;
  border-radius: 50%;
  background: radial-gradient(circle at 40% 40%, rgba(65, 102, 88, 0.22), rgba(65, 102, 88, 0.05) 68%);
}

.guide-art__bubble {
  position: absolute;
  z-index: 1;
  max-width: 290px;
  padding: 13px 16px;
  border: 1px solid var(--line);
  border-radius: 14px;
  font-size: 12px;
  line-height: 1.6;
  box-shadow: var(--shadow-md);
}

.guide-art__bubble--user {
  top: 30px;
  right: 13px;
  color: #fff;
  background: var(--green);
  border-color: transparent;
  border-radius: 17px 5px 17px 17px;
  transform: rotate(2deg);
}

.guide-art__bubble--ai {
  bottom: 34px;
  left: 5px;
  display: flex;
  align-items: flex-start;
  gap: 9px;
  color: var(--ink-soft);
  background: var(--surface);
  border-radius: 5px 17px 17px 17px;
  transform: rotate(-2deg);
}

.guide-art__dot {
  flex: none;
  width: 8px;
  height: 8px;
  margin-top: 5px;
  border-radius: 50%;
  background: var(--amber);
  box-shadow: 0 0 0 4px var(--amber-soft);
}

.guide-art__tag {
  position: absolute;
  z-index: 2;
  right: 36px;
  bottom: 6px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 10px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--amber-deep);
  background: var(--surface);
  font-size: 10px;
  font-weight: 700;
  box-shadow: var(--shadow-sm);
}

.guide-body {
  padding-top: 6px;
}

.guide-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 286px;
  align-items: start;
  gap: 23px;
}

.guide-panel {
  overflow: hidden;
  padding: 0;
}

.guide-panel__bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 21px;
  border-bottom: 1px solid var(--line-soft);
}

.guide-panel__title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.guide-panel__mark {
  display: grid;
  place-items: center;
  width: 35px;
  height: 35px;
  border-radius: 11px;
  color: var(--amber-deep);
  background: var(--amber-soft);
}

.guide-panel__title strong {
  display: block;
  font-size: 14px;
}

.guide-panel__session {
  display: block;
  margin-top: 2px;
  color: var(--ink-faint);
  font-size: 10px;
}

.guide-chat {
  height: clamp(330px, 46vh, 520px);
  overflow-y: auto;
  padding: 23px 21px;
  background: #fbf9f4;
  scroll-behavior: smooth;
}

.guide-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100%;
  padding: 10px 12px;
  text-align: center;
}

.guide-empty__icon {
  display: grid;
  place-items: center;
  width: 59px;
  height: 59px;
  margin-bottom: 13px;
  border-radius: 50%;
  color: var(--green);
  background: var(--green-soft);
}

.guide-empty h2 {
  margin: 0 0 7px;
  font-family: var(--font-display);
  font-size: 25px;
}

.guide-empty p {
  max-width: 480px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.8;
}

.guide-suggestions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
  max-width: 610px;
  margin-top: 19px;
}

.guide-suggestion {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border: 1px solid var(--line);
  border-radius: 11px;
  padding: 11px 12px;
  color: var(--ink-soft);
  background: rgba(255, 253, 248, 0.76);
  font-family: inherit;
  font-size: 11px;
  line-height: 1.45;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s ease, color 0.18s ease, background 0.18s ease;
}

.guide-suggestion:hover {
  border-color: var(--green-soft);
  color: var(--green);
  background: #fff;
}

.guide-suggestion svg {
  flex: none;
  opacity: 0.65;
}

.guide-turn + .guide-turn {
  margin-top: 22px;
}

.guide-turn__user {
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  gap: 9px;
}

.guide-turn__assistant {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-top: 15px;
}

.guide-avatar {
  flex: none;
  display: grid;
  place-items: center;
  width: 27px;
  height: 27px;
  margin-top: 2px;
  border-radius: 50%;
}

.guide-avatar--user {
  color: var(--ink-soft);
  background: #e8e2d7;
}

.guide-avatar--ai {
  color: var(--green);
  background: var(--green-soft);
}

.guide-bubble {
  padding: 11px 14px;
  font-size: 12px;
  line-height: 1.8;
  overflow-wrap: anywhere;
}

.guide-bubble--user {
  max-width: min(78%, 550px);
  border-radius: 15px 4px 15px 15px;
  color: #fff;
  background: var(--green);
}

.guide-bubble--ai {
  width: min(100%, 630px);
  min-height: 39px;
  border: 1px solid var(--line-soft);
  border-radius: 4px 15px 15px 15px;
  background: #fff;
}

.guide-answer {
  margin: 0;
  white-space: pre-wrap;
  color: var(--ink-soft);
}

.guide-bubble--ai .notice {
  margin: 10px 0 0;
  font-size: 11px;
}

.guide-typing {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 17px;
}

.guide-typing span {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--ink-faint);
  animation: guide-bounce 1.05s infinite ease-in-out;
}

.guide-typing span:nth-child(2) {
  animation-delay: 0.13s;
}

.guide-typing span:nth-child(3) {
  animation-delay: 0.26s;
}

@keyframes guide-bounce {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.45;
  }

  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

.guide-answer-wrap {
  min-width: 0;
  flex: 1;
}

.guide-products {
  width: min(100%, 630px);
  margin-top: 10px;
}

.guide-products__label {
  margin: 0 0 7px;
  color: var(--ink-faint);
  font-size: 10px;
}

.guide-products__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
}

.guide-product {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 2px 8px;
  border: 1px solid var(--line-soft);
  border-radius: 10px;
  padding: 9px 10px;
  color: var(--ink);
  text-decoration: none;
  background: rgba(255, 253, 248, 0.7);
  transition: border-color 0.18s ease, transform 0.18s ease;
}

.guide-product:hover {
  border-color: var(--amber);
  transform: translateY(-1px);
}

.guide-product strong {
  grid-column: 1;
  overflow: hidden;
  font-size: 11px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.guide-product span {
  grid-column: 1;
  color: var(--ink-faint);
  font-size: 9px;
}

.guide-product em {
  grid-column: 2;
  grid-row: 1 / span 2;
  align-self: center;
  color: var(--green);
  font-family: var(--font-display);
  font-size: 14px;
  font-style: normal;
  white-space: nowrap;
}

.guide-products__more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  color: var(--green);
  font-size: 10px;
  font-weight: 700;
  text-decoration: none;
}

.guide-composer {
  padding: 14px 17px 13px;
  border-top: 1px solid var(--line-soft);
  background: #fff;
}

.guide-input {
  display: block;
  width: 100%;
  min-height: 54px;
  max-height: 140px;
  resize: vertical;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 10px 12px;
  color: var(--ink);
  background: #fffdf8;
  font-family: inherit;
  font-size: 12px;
  line-height: 1.65;
  outline: none;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.guide-input:focus {
  border-color: var(--green);
  box-shadow: 0 0 0 3px var(--green-soft);
}

.guide-input:disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.guide-input::placeholder {
  color: var(--ink-faint);
}

.guide-composer__foot {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 30px;
  margin-top: 7px;
}

.guide-composer__foot > div {
  flex: 1;
  min-width: 0;
}

.guide-composer__foot .field__error {
  margin: 0 0 2px;
}

.guide-composer__hint {
  margin: 0;
  color: var(--ink-faint);
  font-size: 9px;
}

.guide-composer__count {
  flex: none;
  color: var(--ink-faint);
  font-size: 10px;
  white-space: nowrap;
}

.guide-send {
  flex: none;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: 50%;
  color: #fff;
  background: var(--green);
  cursor: pointer;
  transition: background 0.18s ease, opacity 0.18s ease;
}

.guide-send:hover:not(:disabled) {
  background: var(--green-deep);
}

.guide-send:disabled {
  cursor: not-allowed;
  opacity: 0.38;
}

.guide-send--stop {
  color: var(--amber-deep);
  background: var(--amber-soft);
}

.guide-send--stop:hover {
  background: var(--amber);
  color: #fff;
}

.guide-aside {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.guide-aside-card {
  padding: 20px;
}

.guide-aside-card h2 {
  margin: 8px 0 12px;
  font-family: var(--font-display);
  font-size: 20px;
  line-height: 1.35;
}

.guide-aside-card ul,
.guide-aside-card ol {
  margin: 0;
  padding-left: 17px;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.8;
}

.guide-aside-card li + li {
  margin-top: 6px;
}

.guide-aside-card strong {
  color: var(--ink);
}

.guide-aside-note {
  margin: 12px 0 0;
  padding-top: 12px;
  border-top: 1px solid var(--line-soft);
  color: var(--ink-faint);
  font-size: 10px;
  line-height: 1.7;
}

.guide-aside-foot {
  display: flex;
  gap: 8px;
  padding: 0 4px;
  color: var(--ink-faint);
  font-size: 10px;
  line-height: 1.65;
}

.guide-aside-foot svg {
  flex: none;
  margin-top: 2px;
  color: var(--amber-deep);
}

@media (max-width: 980px) {
  .guide-hero__inner {
    grid-template-columns: 1fr;
  }

  .guide-hero__art {
    display: none;
  }

  .guide-layout {
    grid-template-columns: 1fr;
  }

  .guide-aside {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }

  .guide-aside-foot {
    grid-column: 1 / -1;
  }
}

@media (max-width: 620px) {
  .guide-hero {
    padding-top: 38px;
  }

  .guide-suggestions,
  .guide-products__grid,
  .guide-aside {
    grid-template-columns: 1fr;
  }

  .guide-chat {
    height: 400px;
    padding: 17px 14px;
  }

  .guide-composer {
    padding: 12px 13px;
  }

  .guide-panel__bar {
    padding: 13px 15px;
  }

  .guide-bubble--user {
    max-width: 85%;
  }
}
</style>
