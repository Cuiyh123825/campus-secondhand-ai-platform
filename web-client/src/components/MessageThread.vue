<script setup lang="ts">
import { Reply } from 'lucide-vue-next'
import type { MessageChild, MessageRoot, MessageTree } from '@/types/api'
import type { MessageReplyTarget } from '@/types/ui'
import { formatDateTime, initialOf } from '@/utils/format'

defineProps<{
  tree: MessageTree
}>()

const emit = defineEmits<{
  (event: 'reply', target: MessageReplyTarget): void
}>()

function replyToRoot(root: MessageRoot): void {
  emit('reply', {
    rootId: root.id,
    replyToUserId: root.userId,
    nickname: root.nickname,
  })
}

function replyToChild(root: MessageRoot, child: MessageChild): void {
  emit('reply', {
    rootId: root.id,
    replyToUserId: child.userId,
    nickname: child.nickname,
  })
}
</script>

<template>
  <div class="message-thread">
    <article v-for="root in tree.roots" :key="root.id" class="message">
      <header class="message__head">
        <span class="message__avatar">{{ initialOf(root.nickname) }}</span>
        <div class="message__who">
          <strong>{{ root.nickname }}</strong>
          <time :datetime="root.createdAt">{{ formatDateTime(root.createdAt) }}</time>
        </div>
        <button type="button" class="message__reply" @click="replyToRoot(root)">
          <Reply :size="13" /> 回复
        </button>
      </header>
      <p class="message__content">{{ root.content }}</p>

      <div v-if="root.children.length" class="message__children">
        <article v-for="child in root.children" :key="child.id" class="message message--child">
          <header class="message__head">
            <span class="message__avatar message__avatar--child">{{ initialOf(child.nickname) }}</span>
            <div class="message__who">
              <strong>{{ child.nickname }}</strong>
              <span v-if="child.replyToNickname" class="message__to">回复 {{ child.replyToNickname }}</span>
              <time :datetime="child.createdAt">{{ formatDateTime(child.createdAt) }}</time>
            </div>
            <button type="button" class="message__reply" @click="replyToChild(root, child)">
              <Reply :size="13" /> 回复
            </button>
          </header>
          <p class="message__content">{{ child.content }}</p>
        </article>
      </div>
    </article>
  </div>
</template>

<style scoped>
.message-thread {
  display: flex;
  flex-direction: column;
  gap: 0;
  border-top: 1px solid var(--line);
}

.message {
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
}

.message--child {
  padding: 14px 0;
  border-bottom: 1px solid var(--line-soft);
}

.message--child:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.message__head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.message__avatar {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  color: var(--accent);
  background: var(--accent-soft);
  font-size: 13px;
  font-weight: 600;
}

.message__avatar--child {
  width: 26px;
  height: 26px;
  color: var(--ink-soft);
  background: var(--surface-muted);
  font-size: 12px;
}

.message__who {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.message__who strong {
  color: var(--ink);
  font-size: 13px;
  font-weight: 600;
  line-height: 1.4;
}

.message__who time {
  color: var(--ink-faint);
  font-size: 12px;
}

.message__to {
  color: var(--ink-faint);
  font-size: 12px;
}

.message__reply {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
  margin-left: auto;
  padding: 4px 6px;
  border: 0;
  border-radius: var(--radius-sm);
  color: var(--ink-faint);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.message__reply:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.message__content {
  margin: 10px 0 0 40px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.75;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.message--child .message__content {
  margin-left: 36px;
}

.message__children {
  display: flex;
  flex-direction: column;
  margin: 14px 0 0 40px;
  padding-left: 16px;
  border-left: 1px solid var(--line);
}

@media (max-width: 560px) {
  .message__content,
  .message--child .message__content {
    margin-left: 0;
  }

  .message__children {
    margin-left: 6px;
    padding-left: 12px;
  }
}
</style>
