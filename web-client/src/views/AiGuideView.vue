<script setup lang="ts">
import { nextTick, onBeforeUnmount, reactive, ref } from 'vue'
import { ArrowRight, Plus, Send, Square } from 'lucide-vue-next'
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
    <div class="container">
      <header class="guide-head">
        <h1>AI 导购</h1>
        <p class="guide-head__lead">
          用一句话说明预算、用途和成色。系统会先在售商品中检索，再让模型基于检索结果给出建议。
        </p>
        <div class="guide-head__meta">
          <ServiceStatus />
          <span class="guide-head__note">只推荐在售商品，会保留本次会话最近几轮追问</span>
        </div>
      </header>

      <div class="guide-layout">
        <section class="guide-panel" aria-label="AI 导购对话">
          <header class="guide-panel__bar">
            <div class="guide-panel__title">
              <span class="guide-panel__label">对话</span>
              <span class="guide-panel__status">
                {{ conversationId ? '会话已连接' : '等待提问' }}
              </span>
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

          <div ref="chatRef" class="guide-chat" role="log" aria-label="AI 导购对话记录">
            <div v-if="!turns.length" class="guide-empty">
              <h2>先说你想找什么</h2>
              <p>预算、用途、成色或关键词都可以。也可以直接点下面的问法。</p>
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
                :class="{ 'guide-turn--streaming': turn.streaming }"
              >
                <div class="guide-turn__user">
                  <span class="guide-role">你</span>
                  <p class="guide-bubble guide-bubble--user">{{ turn.question }}</p>
                </div>

                <div class="guide-turn__assistant">
                  <span class="guide-role guide-role--assistant">导购</span>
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
                        本次回答可能使用了降级策略：在售样本不足或模型暂不可用，请以商品详情为准。
                      </p>
                    </div>

                    <div v-if="turn.products.length" class="guide-products">
                      <p class="guide-products__label">检索到的在售商品</p>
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
                        去商品列表继续看看 <ArrowRight :size="13" />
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
              placeholder="例如：500 元以内九成新自行车，最好在学校附近"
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
          <section class="guide-aside__block">
            <h2>怎样提问</h2>
            <ul>
              <li><strong>预算</strong>：给出范围，例如“300 到 500 元”。</li>
              <li><strong>用途</strong>：说明场景，例如“宿舍学习桌”“校园代步”。</li>
              <li><strong>成色</strong>：九成新、全新或有使用痕迹都可以直接说。</li>
              <li><strong>关键词</strong>：物品名越明确，检索越稳定。</li>
            </ul>
          </section>

          <section class="guide-aside__block">
            <h2>检索和回答流程</h2>
            <ol>
              <li>从 MySQL 的在售商品中按条件检索。</li>
              <li>把匹配到的商品摘要拼进 Prompt。</li>
              <li>由 DeepSeek 流式生成推荐和理由。</li>
            </ol>
            <p class="guide-aside__note">
              若样本不足或模型暂时不可用，会显示降级提示；商品信息仍以详情页为准。
            </p>
          </section>

          <p class="guide-aside__foot">当前上下文在本次会话期间保留，开始新对话会清除。</p>
        </aside>
      </div>
    </div>
  </div>
</template>

<style scoped>
.guide-page {
  padding: 42px 0 64px;
}

.guide-head {
  max-width: 760px;
  margin-bottom: 26px;
}

.guide-head h1 {
  margin: 0 0 10px;
  font-size: clamp(30px, 4vw, 38px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.guide-head__lead {
  margin: 0 0 16px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.85;
}

.guide-head__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.guide-head__note {
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.6;
}

.guide-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  align-items: start;
  gap: 28px;
}

.guide-panel {
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.guide-panel__bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 13px 18px;
  border-bottom: 1px solid var(--line-soft);
}

.guide-panel__title {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.guide-panel__label {
  font-size: 14px;
  font-weight: 600;
}

.guide-panel__status {
  color: var(--ink-faint);
  font-size: 12px;
}

.guide-chat {
  height: clamp(360px, 48vh, 560px);
  overflow-y: auto;
  padding: 22px 20px;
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

.guide-empty h2 {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 600;
}

.guide-empty p {
  max-width: 480px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.guide-suggestions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
  max-width: 620px;
  margin-top: 22px;
}

.guide-suggestion {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  background: var(--surface);
  font-size: 12px;
  line-height: 1.5;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, color 0.16s ease;
}

.guide-suggestion:hover {
  border-color: var(--accent);
  color: var(--ink);
}

.guide-suggestion svg {
  flex: none;
  color: var(--ink-faint);
}

.guide-turn + .guide-turn {
  margin-top: 22px;
  padding-top: 22px;
  border-top: 1px solid var(--line-soft);
}

.guide-turn__user,
.guide-turn__assistant {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.guide-turn__user {
  justify-content: flex-end;
}

.guide-turn__assistant {
  margin-top: 14px;
}

.guide-role {
  flex: none;
  width: 30px;
  padding-top: 7px;
  color: var(--ink-faint);
  font-size: 11px;
  text-align: right;
}

.guide-role--assistant {
  text-align: left;
}

.guide-bubble {
  min-width: 0;
  font-size: 13px;
  line-height: 1.8;
  overflow-wrap: anywhere;
}

.guide-bubble--user {
  max-width: min(78%, 560px);
  margin: 0;
  padding: 9px 13px;
  border: 1px solid var(--accent-soft);
  border-radius: var(--radius-sm);
  color: var(--ink);
  background: var(--accent-soft);
}

.guide-bubble--ai {
  min-height: 28px;
}

.guide-answer {
  margin: 0;
  color: var(--ink);
  white-space: pre-wrap;
}

.guide-answer-wrap {
  min-width: 0;
  flex: 1;
}

.guide-bubble--ai .notice {
  margin: 10px 0 0;
  font-size: 12px;
}

.guide-typing {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 20px;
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

.guide-products {
  margin-top: 14px;
}

.guide-products__label {
  margin: 0 0 8px;
  color: var(--ink-faint);
  font-size: 11px;
}

.guide-products__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.guide-product {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 2px 8px;
  padding: 10px 11px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink);
  text-decoration: none;
  background: var(--surface);
}

.guide-product:hover {
  border-color: var(--accent);
}

.guide-product strong {
  grid-column: 1;
  overflow: hidden;
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.guide-product span {
  grid-column: 1;
  color: var(--ink-faint);
  font-size: 11px;
}

.guide-product em {
  grid-column: 2;
  grid-row: 1 / span 2;
  align-self: center;
  color: var(--ink);
  font-size: 13px;
  font-style: normal;
  font-weight: 600;
  white-space: nowrap;
}

.guide-products__more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 10px;
  color: var(--accent);
  font-size: 12px;
  text-decoration: none;
}

.guide-composer {
  padding: 13px 16px 12px;
  border-top: 1px solid var(--line-soft);
  background: var(--surface);
}

.guide-input {
  display: block;
  width: 100%;
  min-height: 54px;
  max-height: 140px;
  resize: vertical;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink);
  background: var(--surface);
  font-size: 13px;
  line-height: 1.65;
  outline: none;
}

.guide-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft);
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
  font-size: 11px;
}

.guide-composer__count {
  flex: none;
  color: var(--ink-faint);
  font-size: 11px;
  white-space: nowrap;
}

.guide-send {
  flex: none;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: var(--radius-sm);
  color: #fff;
  background: var(--accent);
  cursor: pointer;
}

.guide-send:hover:not(:disabled) {
  background: var(--accent-strong);
}

.guide-send:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}

.guide-send--stop {
  background: var(--ink);
}

.guide-send--stop:hover {
  background: #000;
}

.guide-aside {
  padding-top: 4px;
}

.guide-aside__block {
  padding-bottom: 20px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--line);
}

.guide-aside__block h2 {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 600;
}

.guide-aside__block ul,
.guide-aside__block ol {
  margin: 0;
  padding-left: 17px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.8;
}

.guide-aside__block li + li {
  margin-top: 5px;
}

.guide-aside__block strong {
  color: var(--ink);
  font-weight: 600;
}

.guide-aside__note {
  margin: 12px 0 0;
  color: var(--ink-faint);
  font-size: 11px;
  line-height: 1.7;
}

.guide-aside__foot {
  margin: 0;
  color: var(--ink-faint);
  font-size: 11px;
  line-height: 1.7;
}

@media (max-width: 980px) {
  .guide-layout {
    grid-template-columns: 1fr;
  }

  .guide-aside {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 20px;
  }

  .guide-aside__block {
    margin-bottom: 0;
  }

  .guide-aside__foot {
    grid-column: 1 / -1;
  }
}

@media (max-width: 620px) {
  .guide-page {
    padding-top: 32px;
  }

  .guide-suggestions,
  .guide-products__grid,
  .guide-aside {
    grid-template-columns: 1fr;
  }

  .guide-chat {
    height: 420px;
    padding: 17px 14px;
  }

  .guide-composer {
    padding: 12px 13px;
  }

  .guide-panel__bar {
    padding: 12px 14px;
  }

  .guide-bubble--user {
    max-width: 85%;
  }

  .guide-role {
    width: 24px;
    font-size: 10px;
  }

  .guide-aside__foot {
    grid-column: auto;
  }
}
</style>
