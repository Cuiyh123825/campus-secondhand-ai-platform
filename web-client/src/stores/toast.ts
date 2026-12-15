import { ref } from 'vue'
import { defineStore } from 'pinia'

export type ToastType = 'success' | 'error' | 'info'

export interface ToastItem {
  id: number
  type: ToastType
  message: string
}

export const useToastStore = defineStore('toast', () => {
  const items = ref<ToastItem[]>([])
  let nextId = 1

  function remove(id: number): void {
    items.value = items.value.filter((item) => item.id !== id)
  }

  function push(message: string, type: ToastType = 'info', duration = 3600): number {
    const id = nextId++
    items.value.push({ id, type, message })
    if (duration > 0) {
      window.setTimeout(() => remove(id), duration)
    }
    return id
  }

  return { items, push, remove }
})
