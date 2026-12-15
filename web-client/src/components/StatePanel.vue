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
    <div class="state-panel__icon">
      <component :is="icon" :size="24" />
    </div>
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
  border: 1px dashed var(--line);
  border-radius: var(--radius-md);
  background: var(--surface-translucent);
  text-align: center;
}

.state-panel__icon {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  margin-bottom: 5px;
  border-radius: 50%;
  color: var(--ink-soft);
  background: var(--bg-deep);
}

.state-panel--error .state-panel__icon {
  color: var(--danger);
  background: var(--danger-soft);
}

.state-panel h3 {
  margin: 0;
  color: var(--ink);
  font-size: 17px;
}

.state-panel p {
  max-width: 480px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.75;
}

.state-panel .btn {
  margin-top: 10px;
}
</style>
