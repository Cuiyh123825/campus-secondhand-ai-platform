<script setup lang="ts">
import { House, Search } from 'lucide-vue-next'
</script>

<template>
  <div class="not-found">
    <div class="container not-found__inner">
      <div class="not-found__code" aria-hidden="true">404</div>
      <div class="not-found__copy">
        <h1>这一页不存在</h1>
        <p>
          链接可能有误，或者内容已经被移除。可以回到首页，或者去商品列表继续浏览。
        </p>
        <div class="not-found__actions">
          <RouterLink :to="{ name: 'home' }" class="btn btn--primary">
            <House :size="16" /> 回到首页
          </RouterLink>
          <RouterLink :to="{ name: 'market' }" class="btn btn--ghost">
            <Search :size="16" /> 去商品列表
          </RouterLink>
        </div>
        <p class="not-found__hint">如果是通过旧链接进入，可以回到首页重新开始。</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.not-found {
  padding: 110px 0 130px;
}

.not-found__inner {
  display: grid;
  grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
  align-items: center;
  gap: 64px;
}

.not-found__code {
  color: var(--bg-deep);
  font-size: clamp(120px, 18vw, 210px);
  font-weight: 600;
  line-height: 0.85;
  letter-spacing: -0.06em;
  user-select: none;
}

.not-found__copy h1 {
  margin: 0 0 14px;
  font-size: clamp(30px, 4vw, 42px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.not-found__copy > p {
  max-width: 500px;
  margin: 0 0 24px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.not-found__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.not-found__copy .not-found__hint {
  margin: 20px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 760px) {
  .not-found {
    padding: 64px 0 80px;
  }

  .not-found__inner {
    grid-template-columns: 1fr;
    gap: 22px;
  }

  .not-found__code {
    font-size: 120px;
  }
}
</style>
