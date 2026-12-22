<script setup lang="ts">
import { computed } from 'vue'
import { orderStatusLabel } from '@/utils/order'

const props = defineProps<{ status: string }>()

const tone = computed(() => props.status.toLowerCase().replace(/_/g, '-'))
</script>

<template>
  <span class="order-status" :class="`order-status--${tone}`">
    {{ orderStatusLabel(status) }}
  </span>
</template>

<style scoped>
.order-status {
  display: inline-flex;
  align-items: center;
  padding: 0.28rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--surface-muted);
  color: var(--ink-soft);
  font-size: 0.78rem;
  font-weight: 700;
  line-height: 1.2;
  white-space: nowrap;
}

.order-status--pending-seller {
  border-color: color-mix(in srgb, var(--warning) 35%, var(--line));
  background: color-mix(in srgb, var(--warning) 12%, var(--surface));
  color: var(--warning);
}

.order-status--confirmed {
  border-color: color-mix(in srgb, var(--accent) 35%, var(--line));
  background: color-mix(in srgb, var(--accent) 10%, var(--surface));
  color: var(--accent-strong);
}

.order-status--handed-over {
  border-color: color-mix(in srgb, var(--accent) 35%, var(--line));
  background: color-mix(in srgb, var(--accent) 10%, var(--surface));
  color: var(--accent-strong);
}

.order-status--completed {
  border-color: color-mix(in srgb, var(--accent) 35%, var(--line));
  background: color-mix(in srgb, var(--accent) 12%, var(--surface));
  color: var(--accent-strong);
}

.order-status--cancelled,
.order-status--expired {
  border-color: var(--line);
  background: var(--surface-muted);
  color: var(--ink-soft);
}
</style>
