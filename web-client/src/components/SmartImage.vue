<script setup lang="ts">
import { computed, ref, watch } from 'vue'

const props = defineProps<{
  src?: string | null
  alt: string
  seed?: string
}>()

const failed = ref(false)
const showImage = computed(() => Boolean(props.src) && !failed.value)

watch(
  () => props.src,
  () => {
    failed.value = false
  },
)

const hue = computed(() => {
  const text = `${props.seed ?? ''}:${props.alt}`
  let hash = 0
  for (const char of text) {
    hash = (hash * 31 + (char.codePointAt(0) ?? 0)) % 360
  }
  return hash
})

const fallbackStyle = computed(() => ({ '--image-hue': String(hue.value) }))
const glyph = computed(() => Array.from(props.alt.trim())[0] || '闲')
</script>

<template>
  <div class="smart-image">
    <img v-if="showImage" :src="props.src || undefined" :alt="props.alt" loading="lazy" @error="failed = true" />
    <div v-else class="smart-image__fallback" :style="fallbackStyle" aria-hidden="true">
      <span class="smart-image__glyph">{{ glyph }}</span>
      <span class="smart-image__text">CAMPUS FINDS</span>
    </div>
  </div>
</template>

<style scoped>
.smart-image {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #e6e0d4;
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
  width: 100%;
  height: 100%;
  gap: 8px;
  color: hsl(var(--image-hue) 32% 25%);
  background:
    radial-gradient(circle at 20% 20%, hsl(var(--image-hue) 48% 86% / 0.95), transparent 42%),
    radial-gradient(circle at 85% 75%, hsl(calc(var(--image-hue) + 30) 46% 80% / 0.85), transparent 45%),
    linear-gradient(135deg, hsl(var(--image-hue) 32% 88%), hsl(calc(var(--image-hue) + 18) 36% 78%));
}

.smart-image__glyph {
  display: grid;
  place-items: center;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  border: 1px solid hsl(var(--image-hue) 30% 40% / 0.25);
  background: hsl(var(--image-hue) 55% 98% / 0.42);
  font-family: var(--font-display);
  font-size: 30px;
  line-height: 1;
}

.smart-image__text {
  font-size: 10px;
  letter-spacing: 0.2em;
  font-weight: 700;
  opacity: 0.65;
}
</style>
