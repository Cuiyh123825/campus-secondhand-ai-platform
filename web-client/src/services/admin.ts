import type { PageResult } from '@/types/api'
import { apiRequest } from './http'
import { buildQuery } from './query'

export type ReportTargetType = 'PRODUCT' | 'USER'
export type ReportStatus = 'OPEN' | 'RESOLVED' | 'DISMISSED'
export type ReportAction = 'DISMISS' | 'TAKE_DOWN_PRODUCT' | 'DISABLE_USER'

export interface ReportItem {
  id: number
  reporterId: number
  reporterNickname: string
  targetType: ReportTargetType
  targetId: number
  targetLabel: string
  reason: string
  status: ReportStatus
  handlerId: number | null
  handleNote: string | null
  createdAt: string
  handledAt: string | null
}

export interface AdminUserItem {
  id: number
  username: string
  nickname: string
  role: 'USER' | 'ADMIN'
  disabled: boolean
  createdAt: string
}

export interface AuditLogItem {
  id: number
  adminId: number
  adminName: string
  action: string
  targetType: string
  targetId: number
  detail: string | null
  createdAt: string
}

export const adminApi = {
  listReports(status: ReportStatus | '', page = 1, size = 20) {
    return apiRequest<PageResult<ReportItem>>(
      `/api/admin/reports${buildQuery({ status: status || undefined, page, size })}`,
    )
  },

  resolveReport(id: number, action: ReportAction, note?: string) {
    return apiRequest<ReportItem>(`/api/admin/reports/${id}/resolve`, {
      method: 'POST',
      body: { action, note },
    })
  },

  listUsers(keyword: string, page = 1, size = 20) {
    return apiRequest<PageResult<AdminUserItem>>(
      `/api/admin/users${buildQuery({ keyword: keyword.trim() || undefined, page, size })}`,
    )
  },

  setUserDisabled(id: number, disabled: boolean, note?: string) {
    return apiRequest<AdminUserItem>(
      `/api/admin/users/${id}/${disabled ? 'disable' : 'enable'}`,
      { method: 'POST', body: note ? { note } : undefined },
    )
  },

  listAuditLogs(page = 1, size = 20) {
    return apiRequest<PageResult<AuditLogItem>>(
      `/api/admin/audit-logs${buildQuery({ page, size })}`,
    )
  },
}
