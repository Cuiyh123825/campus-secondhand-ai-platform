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
          <strong>校园二手交易</strong>
        </div>
        <p>包含商品交易、找货与文案、接口自动化测试的校园项目。</p>
      </div>

      <nav class="site-footer__links" aria-label="页脚链接">
        <RouterLink to="/projects">项目说明</RouterLink>
        <a :href="REPO_URL" target="_blank" rel="noreferrer">GitHub 仓库 <ExternalLink :size="12" /></a>
        <a :href="`${REPO_URL}/blob/main/README.md`" target="_blank" rel="noreferrer">
          项目文档 <ExternalLink :size="12" />
        </a>
      </nav>

      <div class="site-footer__meta">
        <p class="site-footer__note">
          <template v-if="isShowcase">静态展示页 · GitHub Pages</template>
          <template v-else>本地演示 · Vue 3 + Spring Boot + FastAPI</template>
        </p>
        <p class="site-footer__copyright">© {{ year }} 校园二手交易</p>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  margin-top: 88px;
  border-top: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-soft);
}

.site-footer__inner {
  display: grid;
  grid-template-columns: 1.2fr auto;
  gap: 22px 40px;
  padding-top: 36px;
  padding-bottom: 26px;
}

.site-footer__title {
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
}

.site-footer__mark {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: var(--radius-sm);
  color: #fff;
  background: var(--accent);
  font-size: 13px;
  font-weight: 600;
}

.site-footer__brand p {
  max-width: 380px;
  margin: 10px 0 0;
  color: var(--ink-faint);
  font-size: 13px;
  line-height: 1.65;
}

.site-footer__links {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: flex-end;
  gap: 8px 20px;
}

.site-footer__links a {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--ink-soft);
  font-size: 13px;
  text-decoration: none;
}

.site-footer__links a:hover {
  color: var(--ink);
  text-decoration: underline;
}

.site-footer__meta {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 24px;
  padding-top: 18px;
  border-top: 1px solid var(--line-soft);
}

.site-footer__note,
.site-footer__copyright {
  margin: 0;
  color: var(--ink-faint);
  font-size: 12px;
}

@media (max-width: 720px) {
  .site-footer {
    margin-top: 56px;
  }

  .site-footer__inner {
    grid-template-columns: 1fr;
    gap: 20px;
    padding-top: 30px;
  }

  .site-footer__links {
    justify-content: flex-start;
  }

  .site-footer__meta {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }
}
</style>
