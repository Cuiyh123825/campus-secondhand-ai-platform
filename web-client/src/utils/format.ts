import type { Condition, ProductStatus } from '@/types/api'

export const CONDITION_OPTIONS: Array<{ value: Condition; label: string }> = [
  { value: 'NEW', label: '全新' },
  { value: 'LIKE_NEW', label: '九成新' },
  { value: 'GOOD', label: '成色良好' },
  { value: 'FAIR', label: '有使用痕迹' },
]

export const CONDITION_LABELS: Record<Condition, string> = {
  NEW: '全新',
  LIKE_NEW: '九成新',
  GOOD: '成色良好',
  FAIR: '有使用痕迹',
}

export const STATUS_LABELS: Record<ProductStatus, string> = {
  ON_SALE: '在售',
  OFF_SHELF: '已下架',
  RESERVED: '已预定',
  SOLD: '已售出',
}

export function conditionLabel(condition: string): string {
  return CONDITION_LABELS[condition as Condition] ?? condition
}

export function statusLabel(status: string): string {
  return STATUS_LABELS[status as ProductStatus] ?? status
}

export function formatPrice(value: number | string | null | undefined, currency = true): string {
  if (value === null || value === undefined || value === '') {
    return '—'
  }
  const number = Number(value)
  if (!Number.isFinite(number)) {
    return '—'
  }
  const formatted = number.toFixed(2)
  return currency ? `¥${formatted}` : formatted
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  const pad = (part: number) => String(part).padStart(2, '0')
  return `${date.getFullYear()}.${pad(date.getMonth() + 1)}.${pad(date.getDate())}`
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  const pad = (part: number) => String(part).padStart(2, '0')
  return `${date.getFullYear()}.${pad(date.getMonth() + 1)}.${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function initialOf(name: string | null | undefined): string {
  const text = (name ?? '').trim()
  return text ? Array.from(text)[0]! : '同'
}
