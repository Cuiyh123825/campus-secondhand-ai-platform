<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next'
import type { ProjectCardData } from '@/data/showcase'
import { REPO_TREE_URL } from '@/config'

defineProps<{
  project: ProjectCardData
}>()
</script>

<template>
  <article class="project-row">
    <div class="project-row__path">
      <code>{{ project.repoPath }}/</code>
    </div>
    <div class="project-row__body">
      <h3>{{ project.name }}</h3>
      <p>{{ project.description }}</p>
      <p class="project-row__tech">{{ project.tech.join(' · ') }}</p>
    </div>
    <div class="project-row__meta">
      <span class="project-row__stat">{{ project.stats[0]?.value }} {{ project.stats[0]?.label }}</span>
      <a
        class="project-row__link"
        :href="`${REPO_TREE_URL}/${project.repoPath}`"
        target="_blank"
        rel="noreferrer"
        :aria-label="`查看 ${project.name} 源码`"
      >
        源码 <ArrowUpRight :size="13" />
      </a>
    </div>
  </article>
</template>

<style scoped>
.project-row {
  display: grid;
  grid-template-columns: 168px minmax(0, 1fr) 112px;
  gap: 24px;
  padding: 24px 0;
  border-top: 1px solid var(--line);
}

.project-row:last-child {
  border-bottom: 1px solid var(--line);
}

.project-row__path {
  padding-top: 2px;
}

.project-row__path code {
  color: var(--ink-faint);
  font-family: var(--font-mono);
  font-size: 12px;
}

.project-row h3 {
  margin: 0 0 7px;
  font-size: 19px;
  font-weight: 600;
}

.project-row p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.75;
}

.project-row .project-row__tech {
  margin-top: 10px;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.6;
}

.project-row__meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.project-row__stat {
  color: var(--ink-soft);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.project-row__link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
}

.project-row__link:hover {
  color: var(--accent);
  text-decoration: underline;
}

@media (max-width: 820px) {
  .project-row {
    grid-template-columns: 1fr;
    gap: 8px;
    padding: 20px 0;
  }

  .project-row__meta {
    flex-direction: row;
    align-items: center;
    gap: 14px;
    margin-top: 4px;
  }
}
</style>
