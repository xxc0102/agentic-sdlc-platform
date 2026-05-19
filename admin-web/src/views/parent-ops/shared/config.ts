import type { ColumnOption } from '@/types/component'

export interface SearchFormItem {
  key: string
  label: string
  type?: string
  hidden?: boolean
  span?: number
  props?: Record<string, any>
  [key: string]: any
}

export interface ActionButtonLike {
  key: string | number
  label: string
  disabled?: boolean
  auth?: string
  icon?: string
  color?: string
  iconColor?: string
}

export interface SummaryMetric {
  key: string
  label: string
  tone?: 'primary' | 'success' | 'warning' | 'danger' | 'info'
  suffix?: string
}

export interface FilterOption {
  label: string
  value: string | number
}

export interface DomainActionConfig {
  key: string
  label: string
  auth?: string
  type?: 'primary' | 'success' | 'warning' | 'danger' | 'info'
  confirm?: boolean
  confirmText?: string
  payload?: () => Api.ParentOps.DomainActionPayload
}

export interface DomainRowAction extends ActionButtonLike {
  action: string
  confirm?: boolean
  confirmText?: string
  payload?: (row: Api.ParentOps.DomainListItem) => Api.ParentOps.DomainActionPayload
}

export interface DomainPageConfig<T = Api.ParentOps.DomainListItem> {
  domain: string
  title: string
  subtitle: string
  summaryMetrics: SummaryMetric[]
  filters: SearchFormItem[]
  columns: ColumnOption<T>[]
  detailFields: Array<{ key: string; label: string }>
  headerActions?: DomainActionConfig[]
  rowActions?: DomainRowAction[]
  defaultParams?: Partial<Api.ParentOps.DomainSearchParams>
}

export const statusOptions: FilterOption[] = [
  { label: '全部状态', value: '' },
  { label: '进行中', value: 'active' },
  { label: '待处理', value: 'pending' },
  { label: '已完成', value: 'completed' },
  { label: '已停用', value: 'inactive' }
]

export const yesNoOptions: FilterOption[] = [
  { label: '全部', value: '' },
  { label: '是', value: 'true' },
  { label: '否', value: 'false' }
]

export const buildKeywordFilter = (
  label = '关键词',
  key = 'keyword',
  placeholder = '请输入关键词'
): SearchFormItem => ({
  label,
  key,
  type: 'input',
  props: {
    clearable: true,
    placeholder
  }
})

export const buildStatusFilter = (
  label = '状态',
  key = 'status',
  options: FilterOption[] = statusOptions
): SearchFormItem => ({
  label,
  key,
  type: 'select',
  props: {
    clearable: true,
    placeholder: `请选择${label}`,
    options
  }
})

export const buildDateRangeFilter = (
  label = '时间范围',
  key = 'dateRange',
  type: 'daterange' | 'datetimerange' = 'daterange'
): SearchFormItem => ({
  label,
  key,
  type,
  props: {
    clearable: true,
    unlinkPanels: true,
    rangeSeparator: '至',
    startPlaceholder: '开始时间',
    endPlaceholder: '结束时间',
    valueFormat: 'YYYY-MM-DD'
  }
})
