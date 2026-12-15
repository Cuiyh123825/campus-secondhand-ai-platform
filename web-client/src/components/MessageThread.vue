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
              <span v-if="child.replyToNickname" class="message__to">
                回复 {{ child.replyToNickname }}
              </span>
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
  gap: 16px;
}

.message {
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--surface);
}

.message--child {
  padding: 14px;
  border-color: var(--line-soft);
  background: var(--bg);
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
  width: 38px;
  height: 38px;
  border-radius: 50%;
  color: #f9f4e8;
  background: linear-gradient(145deg, #3e7c5f, #274a39);
  font-size: 14px;
  font-weight: 700;
}

.message__avatar--child {
  width: 32px;
  height: 32px;
  color: var(--ink-soft);
  background: var(--amber-bg);
  font-size: 12px;
}

.message__who {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.message__who strong {
  color: var(--ink);
  font-size: 13px;
  line-height: 1.4;
}

.message__who time {
  color: var(--ink-faint);
  font-size: 11px;
}

.message__to {
  color: var(--amber-deep);
  font-size: 11px;
  font-weight: 600;
}

.message__reply {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
  margin-left: auto;
  padding: 4px 8px;
  border: 0;
  border-radius: 7px;
  color: var(--ink-faint);
  background: transparent;
  font-size: 11px;
  cursor: pointer;
}

.message__reply:hover {
  color: var(--green);
  background: var(--green-soft);
}

.message__content {
  margin: 11px 0 0 48px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.message--child .message__content {
  margin-left: 42px;
}

.message__children {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-top: 14px;
  margin-left: 48px;
  padding-left: 14px;
  border-left: 2px solid var(--green-soft);
}

.message--child + .message--child {
  margin-top: 0;
}

@media (max-width: 560px) {
  .message {
    padding: 14px;
  }

  .message--child {
    padding: 12px;
  }

  .message__content,
  .message--child .message__content {
    margin-left: 0;
  }

  .message__children {
    margin-left: 10px;
    padding-left: 11px;
  }
}
</style>
