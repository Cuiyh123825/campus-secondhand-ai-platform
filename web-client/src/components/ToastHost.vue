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
        <component :is="icon[item.type]" :size="16" />
        <span>{{ item.message }}</span>
        <button type="button" class="toast__close" aria-label="关闭提示" @click="toast.remove(item.id)">
          <X :size="13" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-host {
  position: fixed;
  top: 78px;
  right: max(18px, 4vw);
  z-index: 80;
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: min(350px, calc(100vw - 36px));
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  color: var(--ink);
  background: var(--surface);
  box-shadow: var(--shadow-menu);
  font-size: 13px;
  line-height: 1.55;
  pointer-events: auto;
}

.toast > svg {
  flex-shrink: 0;
  margin-top: 2px;
  color: var(--accent);
}

.toast--error {
  border-color: #f1c9c4;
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
  border-radius: var(--radius-sm);
  color: var(--ink-faint);
  background: transparent;
  cursor: pointer;
}

.toast__close:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 160ms ease,
    transform 160ms ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
