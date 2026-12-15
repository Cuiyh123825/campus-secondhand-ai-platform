<script setup lang="ts">
import { Compass, House, Search } from 'lucide-vue-next'
</script>

<template>
  <div class="not-found">
    <div class="not-found__grid" aria-hidden="true"></div>
    <div class="container not-found__inner">
      <div class="not-found__art" aria-hidden="true">
        <span class="not-found__number">404</span>
        <div class="not-found__card">
          <span class="not-found__tape"></span>
          <div class="not-found__card-icon"><Compass :size="32" /></div>
          <p>这件闲置暂时找不到</p>
          <small>可能已经下架，或者被下一位同学带走了。</small>
        </div>
        <span class="not-found__scribble"></span>
      </div>
      <div class="not-found__copy">
        <p class="eyebrow">LOST &amp; FOUND</p>
        <h1>这一页，<br /><em>还没有被摆上货架。</em></h1>
        <p>
          链接可能写错了，或者内容已经被移走。没关系，回到首页，或者去市集里继续看看有没有合适的闲置。
        </p>
        <div class="not-found__actions">
          <RouterLink :to="{ name: 'home' }" class="btn btn--primary">
            <House :size="16" /> 回到首页
          </RouterLink>
          <RouterLink :to="{ name: 'market' }" class="btn btn--ghost">
            <Search :size="16" /> 去校园市集
          </RouterLink>
        </div>
        <p class="not-found__hint">如果你是从旧链接过来的，试试回到首页重新进入。</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.not-found {
  position: relative;
  min-height: 62vh;
  padding: 70px 0 96px;
  overflow: hidden;
}

.not-found__grid {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(126, 114, 96, 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(126, 114, 96, 0.06) 1px, transparent 1px);
  background-size: 42px 42px;
  mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.6), transparent 85%);
  pointer-events: none;
}

.not-found__inner {
  position: relative;
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  align-items: center;
  gap: 65px;
}

.not-found__art {
  position: relative;
  min-height: 330px;
}

.not-found__number {
  position: absolute;
  top: 0;
  left: 8px;
  color: transparent;
  font-family: var(--font-display);
  font-size: clamp(105px, 15vw, 180px);
  font-weight: 700;
  line-height: 0.9;
  letter-spacing: -0.08em;
  -webkit-text-stroke: 1px rgba(65, 102, 88, 0.22);
  user-select: none;
}

.not-found__card {
  position: absolute;
  top: 100px;
  left: 50%;
  z-index: 1;
  width: min(268px, 80%);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 24px 20px;
  text-align: center;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  transform: translateX(-50%) rotate(-4deg);
}

.not-found__tape {
  position: absolute;
  top: -13px;
  left: 50%;
  width: 78px;
  height: 23px;
  background: rgba(200, 154, 78, 0.28);
  transform: translateX(-50%) rotate(-2deg);
}

.not-found__card-icon {
  display: grid;
  place-items: center;
  width: 62px;
  height: 62px;
  margin: 0 auto 13px;
  border-radius: 50%;
  color: var(--green);
  background: var(--green-soft);
}

.not-found__card p {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: 18px;
}

.not-found__card small {
  color: var(--ink-faint);
  font-size: 11px;
  line-height: 1.6;
}

.not-found__scribble {
  position: absolute;
  right: 32px;
  bottom: 37px;
  width: 78px;
  height: 47px;
  border-bottom: 1px solid var(--amber);
  border-radius: 0 0 90% 0;
  transform: rotate(-18deg);
}

.not-found__copy .eyebrow {
  margin-bottom: 14px;
}

.not-found__copy h1 {
  margin: 0 0 19px;
  font-family: var(--font-display);
  font-size: clamp(37px, 4.8vw, 61px);
  line-height: 1.12;
  letter-spacing: -0.045em;
}

.not-found__copy h1 em {
  color: var(--green);
  font-style: normal;
  background: linear-gradient(transparent 76%, rgba(200, 154, 78, 0.34) 76%);
}

.not-found__copy > p:not(.eyebrow, .not-found__hint) {
  max-width: 500px;
  margin: 0 0 25px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.not-found__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.not-found__hint {
  margin: 21px 0 0;
  color: var(--ink-faint);
  font-size: 11px;
}

@media (max-width: 800px) {
  .not-found__inner {
    grid-template-columns: 1fr;
    gap: 24px;
  }

  .not-found__art {
    min-height: 285px;
  }

  .not-found__card {
    top: 74px;
  }
}

@media (max-width: 480px) {
  .not-found {
    padding-top: 42px;
  }

  .not-found__art {
    min-height: 260px;
  }

  .not-found__number {
    font-size: 118px;
  }

  .not-found__card {
    width: 228px;
  }
}
</style>
