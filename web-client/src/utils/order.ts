import type { OrderAction, OrderDetail, OrderRole, OrderStatus } from '@/types/api'
import { formatDateTime } from './format'

export const ORDER_STATUS_LABELS: Record<OrderStatus, string> = {
  PENDING_SELLER: '待卖家确认',
  CONFIRMED: '待交接',
  HANDED_OVER: '待买家确认',
  COMPLETED: '已完成',
  CANCELLED: '已取消',
  EXPIRED: '已过期',
}

export const ORDER_STATUS_OPTIONS: Array<{ value: OrderStatus; label: string }> = [
  { value: 'PENDING_SELLER', label: ORDER_STATUS_LABELS.PENDING_SELLER },
  { value: 'CONFIRMED', label: ORDER_STATUS_LABELS.CONFIRMED },
  { value: 'HANDED_OVER', label: ORDER_STATUS_LABELS.HANDED_OVER },
  { value: 'COMPLETED', label: ORDER_STATUS_LABELS.COMPLETED },
  { value: 'CANCELLED', label: ORDER_STATUS_LABELS.CANCELLED },
  { value: 'EXPIRED', label: ORDER_STATUS_LABELS.EXPIRED },
]

export const ORDER_ACTION_LABELS: Record<OrderAction, string> = {
  ACCEPT: '接受订单',
  CANCEL: '取消订单',
  HANDOVER: '确认已交付',
  COMPLETE: '确认收货',
}

export const ORDER_ROLE_LABELS: Record<OrderRole, string> = {
  BUYER: '买家',
  SELLER: '卖家',
}

const OPERATOR_ROLE_LABELS: Record<string, string> = {
  BUYER: '买家',
  SELLER: '卖家',
  SYSTEM: '系统',
  ADMIN: '管理员',
}

const TERMINAL_STATUSES: OrderStatus[] = ['COMPLETED', 'CANCELLED', 'EXPIRED']
const ORDER_ACTIONS: OrderAction[] = ['ACCEPT', 'CANCEL', 'HANDOVER', 'COMPLETE']

export function orderStatusLabel(status: string): string {
  return ORDER_STATUS_LABELS[status as OrderStatus] ?? status
}

export function orderActionLabel(action: string): string {
  return ORDER_ACTION_LABELS[action as OrderAction] ?? action
}

export function isOrderAction(value: string): value is OrderAction {
  return ORDER_ACTIONS.includes(value as OrderAction)
}

export function orderActions(actions: string[] | null | undefined): OrderAction[] {
  if (!actions?.length) {
    return []
  }
  return Array.from(new Set(actions.filter(isOrderAction)))
}

export function isTerminalOrderStatus(status: string): boolean {
  return TERMINAL_STATUSES.includes(status as OrderStatus)
}

export function orderOperatorRoleLabel(role: string): string {
  return OPERATOR_ROLE_LABELS[role] ?? role
}

export function orderDeadlineText(
  order: Pick<OrderDetail, 'status' | 'expiresAt'>,
): string {
  if (!order.expiresAt || isTerminalOrderStatus(order.status)) {
    return ''
  }
  const prefix =
    order.status === 'PENDING_SELLER'
      ? '卖家确认截止'
      : order.status === 'CONFIRMED'
        ? '交易确认截止'
        : '处理截止'
  return `${prefix}：${formatDateTime(order.expiresAt)}`
}

export function newIdempotencyKey(): string {
  if (typeof globalThis.crypto !== 'undefined' && typeof globalThis.crypto.randomUUID === 'function') {
    return globalThis.crypto.randomUUID()
  }
  return `idem-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`
}

export function toLocalDateTime(value: string): string | null {
  const text = value.trim()
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?$/.test(text)) {
    return null
  }
  if (Number.isNaN(new Date(text).getTime())) {
    return null
  }
  return text.length === 16 ? `${text}:00` : text
}
