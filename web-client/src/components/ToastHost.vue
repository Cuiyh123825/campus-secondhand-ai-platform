<script setup lang="ts">
import { CircleAlert, CircleCheck, Info, X } from 'lucide-vue-next'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

const icon = {
  success: CircleCheck,
  error: CircleAlert,
  info: Info,
} as const
</script>

<template>
  <div class="toast-host" aria-live="polite">
    <TransitionGroup name="toast">
      <div
        v-for="item in toast.items"
        :key="item.id"
        class="toast"
        :class="`toast--${item.type}`"
        :role="item.type === 'error' ? 'alert' : 'status'"
      >
        <component :is="icon[item.type]" :size="17" />
        <span>{{ item.message }}</span>
        <button type="button" class="toast__close" aria-label="关闭提示" @click="toast.remove(item.id)">
          <X :size="14" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-host {
  position: fixed;
  top: 82px;
  right: max(18px, 4vw);
  z-index: 80;
  display: flex;
  flex-direction: column;
  gap: 9px;
  width: min(350px, calc(100vw - 36px));
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 13px;
  border: 1px solid var(--line);
  border-radius: 13px;
  color: var(--ink);
  background: var(--surface);
  box-shadow: var(--shadow-md);
  font-size: 13px;
  line-height: 1.55;
  pointer-events: auto;
}

.toast > svg {
  flex-shrink: 0;
  margin-top: 2px;
  color: var(--green);
}

.toast--error {
  border-color: rgba(178, 74, 61, 0.25);
}

.toast--error > svg {
  color: var(--danger);
}

.toast--info > svg {
  color: var(--ink-soft);
}

.toast span {
  flex: 1;
}

.toast__close {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 22px;
  height: 22px;
  border: 0;
  border-radius: 50%;
  color: var(--ink-faint);
  background: transparent;
  cursor: pointer;
}

.toast__close:hover {
  color: var(--ink);
  background: var(--bg-deep);
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 180ms ease,
    transform 180ms ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-6px) scale(0.98);
}
</style>
