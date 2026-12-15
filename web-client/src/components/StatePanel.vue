<script setup lang="ts">
import { computed } from 'vue'
import { CircleAlert, Info, PackageOpen } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    title: string
    description?: string
    tone?: 'empty' | 'error' | 'info'
    actionLabel?: string
  }>(),
  { tone: 'empty' },
)

defineEmits<{
  (event: 'action'): void
}>()

const icon = computed(() => {
  if (props.tone === 'error') {
    return CircleAlert
  }
  if (props.tone === 'info') {
    return Info
  }
  return PackageOpen
})
</script>

<template>
  <div class="state-panel" :class="`state-panel--${tone}`" role="status">
    <component :is="icon" :size="26" aria-hidden="true" />
    <h3>{{ title }}</h3>
    <p v-if="description">{{ description }}</p>
    <button v-if="actionLabel" type="button" class="btn btn--ghost btn--sm" @click="$emit('action')">
      {{ actionLabel }}
    </button>
  </div>
</template>

<style scoped>
.state-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 46px 24px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  color: var(--ink-faint);
  text-align: center;
}

.state-panel--error > svg {
  color: var(--danger);
}

.state-panel h3 {
  margin: 6px 0 0;
  color: var(--ink);
  font-size: 16px;
  font-weight: 600;
}

.state-panel p {
  max-width: 480px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.7;
}

.state-panel .btn {
  margin-top: 10px;
}
</style>
