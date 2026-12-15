<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ImageOff } from 'lucide-vue-next'

const props = defineProps<{
  src?: string | null
  alt: string
}>()

const failed = ref(false)
const showImage = computed(() => Boolean(props.src) && !failed.value)

watch(
  () => props.src,
  () => {
    failed.value = false
  },
)
</script>

<template>
  <div class="smart-image">
    <img
      v-if="showImage"
      :src="props.src || undefined"
      :alt="props.alt"
      loading="lazy"
      decoding="async"
      @error="failed = true"
    />
    <div v-else class="smart-image__fallback" role="img" :aria-label="`${props.alt}（暂无图片）`">
      <ImageOff :size="22" aria-hidden="true" />
      <span>暂无图片</span>
    </div>
  </div>
</template>

<style scoped>
.smart-image {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: var(--surface-muted);
}

.smart-image img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.smart-image__fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  height: 100%;
  color: var(--ink-faint);
  background: var(--surface-muted);
  font-size: 12px;
}
</style>
