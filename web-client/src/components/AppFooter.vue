<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { ExternalLink } from 'lucide-vue-next'
import { isShowcase, REPO_URL } from '@/config'

const year = new Date().getFullYear()
</script>

<template>
  <footer class="site-footer">
    <div class="container site-footer__inner">
      <div class="site-footer__brand">
        <div class="site-footer__title">
          <span class="site-footer__mark">拾</span>
          <strong>校园二手闲置</strong>
        </div>
        <p>让闲置遇见下一位同学，也让工程能力被看见。</p>
      </div>

      <div class="site-footer__links">
        <RouterLink to="/projects">项目总览</RouterLink>
        <a :href="REPO_URL" target="_blank" rel="noreferrer">GitHub 仓库 <ExternalLink :size="13" /></a>
        <a :href="`${REPO_URL}/blob/main/README.md`" target="_blank" rel="noreferrer">
          项目说明 <ExternalLink :size="13" />
        </a>
      </div>

      <p class="site-footer__note">
        <template v-if="isShowcase">静态展示页 · 数据与预览为演示内容 · GitHub Pages</template>
        <template v-else>本地工程演示 · Vue 3 + Spring Boot + FastAPI</template>
      </p>
      <p class="site-footer__copyright">© {{ year }} Campus Finds. Built as a full-stack learning project.</p>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  margin-top: 72px;
  border-top: 1px solid var(--line);
  background: #2a332d;
  color: #e8e1d2;
}

.site-footer__inner {
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 30px 42px;
  padding-top: 42px;
  padding-bottom: 26px;
}

.site-footer__brand p {
  max-width: 340px;
  margin: 12px 0 0;
  color: rgba(232, 225, 210, 0.62);
  font-size: 13px;
  line-height: 1.8;
}

.site-footer__title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-display);
  font-size: 19px;
}

.site-footer__mark {
  display: grid;
  place-items: center;
  width: 31px;
  height: 31px;
  border-radius: 10px;
  color: #2a332d;
  background: #dfc596;
  font-size: 18px;
}

.site-footer__links {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: flex-end;
  gap: 10px 20px;
}

.site-footer__links a {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: rgba(232, 225, 210, 0.82);
  font-size: 12px;
  text-decoration: none;
}

.site-footer__links a:hover {
  color: #fff;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.site-footer__note,
.site-footer__copyright {
  grid-column: 1 / -1;
  margin: 0;
  color: rgba(232, 225, 210, 0.42);
  font-size: 11px;
}

.site-footer__note {
  padding-top: 20px;
  border-top: 1px solid rgba(232, 225, 210, 0.12);
}

.site-footer__copyright {
  margin-top: -20px;
  font-size: 10px;
}

@media (max-width: 720px) {
  .site-footer {
    margin-top: 48px;
  }

  .site-footer__inner {
    grid-template-columns: 1fr;
    gap: 22px;
    padding-top: 32px;
  }

  .site-footer__links {
    justify-content: flex-start;
  }

  .site-footer__copyright {
    margin-top: -10px;
  }
}
</style>
