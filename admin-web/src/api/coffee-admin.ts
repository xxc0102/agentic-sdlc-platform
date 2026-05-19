import request from '@/utils/http'

export interface AdminListQuery {
  current?: number
  size?: number
  keyword?: string
  status?: string
  category?: string
  refundStatus?: string
  fulfillmentType?: string
}

export interface AdminOrderListQuery extends AdminListQuery {
  refundStatus?: string
  fulfillmentType?: string
}

export interface AdminActionPayload {
  id?: string | number
  ids?: Array<string | number>
  title?: string
  name?: string
  code?: string
  remark?: string
  description?: string
  status?: string
  basePrice?: string | number
  stockQuantity?: number
  sortOrder?: number
  categoryId?: string
  imageAssetId?: string
  isRecommend?: boolean
  selectionMode?: string
  items?: Array<Record<string, unknown>>
  specBindings?: Array<Record<string, unknown>>
  refundAmount?: string | number
}

export interface AdminListResponse<T = Record<string, unknown>> {
  records: T[]
  current: number
  size: number
  total: number
}

const adminUrl = (domain: string, suffix = '') => {
  const normalized = domain.replace(/^\/+|\/+$/g, '')
  const extra = suffix ? `/${suffix.replace(/^\/+/, '')}` : ''
  return `/api/admin/${normalized}${extra}`
}

export function fetchAdminCoffeeOverview<T = Record<string, unknown>>(domain: string) {
  return request.get<T>({
    url: adminUrl(domain, 'overview')
  })
}

export function fetchAdminCoffeeList<T = Record<string, unknown>>(domain: string, params: AdminListQuery) {
  return request.get<AdminListResponse<T>>({
    url: adminUrl(domain),
    params
  })
}

export function fetchAdminCoffeeDetail<T = Record<string, unknown>>(domain: string, id: string | number) {
  return request.get<T>({
    url: adminUrl(domain, String(id))
  })
}

export function submitAdminCoffeeAction<T = Record<string, unknown>>(
  domain: string,
  action: string,
  data?: AdminActionPayload
) {
  return request.post<T>({
    url: adminUrl(domain, action),
    data,
    showSuccessMessage: true
  })
}
