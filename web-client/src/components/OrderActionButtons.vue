<script setup lang="ts">
import { computed } from 'vue'
import type { OrderAction } from '@/types/api'
import { orderActionLabel, orderActions } from '@/utils/order'

const props = defineProps<{
  actions: string[]
  busy?: boolean
}>()

const emit = defineEmits<{
  action: [action: OrderAction]
}>()

const availableActions = computed(() => orderActions(props.actions))
</script>

<template>
  <div v-if="availableActions.length" class="order-actions">
    <button
      v-for="action in availableActions"
      :key="action"
      type="button"
      class="btn order-actions__button"
      :class="{
        'btn--primary': action !== 'CANCEL',
        'btn--ghost': action === 'CANCEL',
        'order-actions__button--cancel': action === 'CANCEL',
      }"
      :disabled="busy"
      @click="emit('action', action)"
    >
      {{ orderActionLabel(action) }}
    </button>
  </div>
</template>

<style scoped>
.order-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.order-actions__button {
  min-width: 7.5rem;
}

.order-actions__button--cancel {
  color: var(--danger);
  border-color: color-mix(in srgb, var(--danger) 28%, var(--line));
}
</style>
