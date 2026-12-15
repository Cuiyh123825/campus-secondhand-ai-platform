<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next'
import type { ProjectCardData } from '@/data/showcase'
import { REPO_TREE_URL } from '@/config'

defineProps<{
  project: ProjectCardData
}>()
</script>

<template>
  <article class="project-card" :class="`project-card--${project.accent}`">
    <div class="project-card__top">
      <span class="project-card__index">{{ project.index }}</span>
      <span class="project-card__tagline">{{ project.tagline }}</span>
    </div>
    <h3>{{ project.name }}</h3>
    <p>{{ project.description }}</p>
    <div class="project-card__tech">
      <span v-for="tech in project.tech" :key="tech" class="chip">{{ tech }}</span>
    </div>
    <div class="project-card__bottom">
      <dl class="project-card__stats">
        <div v-for="stat in project.stats" :key="stat.label">
          <dt>{{ stat.label }}</dt>
          <dd>{{ stat.value }}</dd>
        </div>
      </dl>
      <a
        class="project-card__link"
        :href="`${REPO_TREE_URL}/${project.repoPath}`"
        target="_blank"
        rel="noreferrer"
        :aria-label="`查看 ${project.name} 源码`"
      >
        源码 <ArrowUpRight :size="15" />
      </a>
    </div>
  </article>
</template>

<style scoped>
.project-card {
  --project-accent: var(--green);
  --project-soft: var(--green-soft);
  display: flex;
  flex-direction: column;
  min-height: 100%;
  padding: 24px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  transition:
    transform 180ms ease,
    box-shadow 180ms ease;
}

.project-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-md);
}

.project-card--amber {
  --project-accent: var(--amber);
  --project-soft: var(--amber-soft);
}

.project-card--blue {
  --project-accent: #476a8c;
  --project-soft: #dce6f1;
}

.project-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.project-card__index {
  color: var(--project-accent);
  font-family: var(--font-display);
  font-size: 26px;
  line-height: 1;
}

.project-card__tagline {
  padding: 4px 9px;
  border-radius: 999px;
  color: var(--project-accent);
  background: var(--project-soft);
  font-size: 11px;
  font-weight: 700;
}

.project-card h3 {
  margin: 0 0 10px;
  color: var(--ink);
  font-size: 19px;
  line-height: 1.4;
}

.project-card p {
  flex: 1;
  margin: 0 0 18px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.75;
}

.project-card__tech {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 21px;
}

.project-card__tech .chip {
  padding: 3px 8px;
  font-size: 10px;
}

.project-card__bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  padding-top: 15px;
  border-top: 1px solid var(--line-soft);
}

.project-card__stats {
  display: flex;
  gap: 18px;
  margin: 0;
}

.project-card__stats div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.project-card__stats dt {
  color: var(--ink-faint);
  font-size: 10px;
}

.project-card__stats dd {
  margin: 0;
  color: var(--ink);
  font-size: 12px;
  font-weight: 700;
}

.project-card__link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
  color: var(--project-accent);
  font-size: 12px;
  font-weight: 700;
  text-decoration: none;
}

.project-card__link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

@media (max-width: 640px) {
  .project-card {
    padding: 20px;
  }
}
</style>
