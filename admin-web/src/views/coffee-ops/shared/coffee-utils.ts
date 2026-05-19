import type {
  CoffeeOrderFulfillmentType,
  CoffeeOrderRefundStatus,
  CoffeeOrderStatus,
  CoffeePaymentStatus,
  CoffeeProductStatus,
  CoffeeRefundStatus,
  CoffeeSpecSelectionMode
} from '../../../../../shared-contracts/src/enums'

export const formatCurrency = (amount?: string | number | null) => {
  const value = Number(amount ?? 0)
  return `¥${value.toFixed(2)}`
}

export const formatDateTime = (value?: string | null) => {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate()
  ).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(
    date.getMinutes()
  ).padStart(2, '0')}`
}

export const fulfillmentTypeTextMap: Record<CoffeeOrderFulfillmentType, string> = {
  DINE_IN: '堂食',
  TAKEAWAY: '外带'
}

export const productStatusTextMap: Record<CoffeeProductStatus, string> = {
  ACTIVE: '上架中',
  OFF_SHELF: '已下架',
  SOLD_OUT: '已售罄'
}

export const productStatusTagMap: Record<CoffeeProductStatus, 'success' | 'warning' | 'info'> = {
  ACTIVE: 'success',
  OFF_SHELF: 'info',
  SOLD_OUT: 'warning'
}

export const orderStatusTextMap: Record<CoffeeOrderStatus, string> = {
  WAITING_PREPARATION: '待制作',
  PREPARING: '制作中',
  COMPLETED: '已完成',
  CANCELLED: '已取消',
  REFUNDED: '已退款'
}

export const orderStatusTagMap: Record<CoffeeOrderStatus, 'warning' | 'primary' | 'success' | 'info' | 'danger'> =
  {
    WAITING_PREPARATION: 'warning',
    PREPARING: 'primary',
    COMPLETED: 'success',
    CANCELLED: 'info',
    REFUNDED: 'danger'
  }

export const paymentStatusTextMap: Record<CoffeePaymentStatus, string> = {
  PENDING: '待支付',
  PAID: '已支付',
  PARTIALLY_REFUNDED: '部分退款',
  REFUNDED: '已退款',
  VOIDED: '已作废'
}

export const refundStatusTextMap: Record<CoffeeOrderRefundStatus, string> = {
  NONE: '无退款',
  PARTIAL: '部分退款',
  FULL: '全额退款'
}

export const refundRecordStatusTextMap: Record<CoffeeRefundStatus, string> = {
  PENDING: '处理中',
  SUCCEEDED: '成功',
  FAILED: '失败',
  CANCELLED: '已取消'
}

export const specSelectionModeTextMap: Record<CoffeeSpecSelectionMode, string> = {
  SINGLE: '单选',
  MULTIPLE: '多选'
}

export const takeFirstEnabledTableId = (tables: Api.Coffee.StoreTableSummary[]) => {
  return tables.find((item) => item.isActive && item.isDefault)?.tableId || tables.find((item) => item.isActive)?.tableId
}

export const getFulfillmentTypeText = (value: CoffeeOrderFulfillmentType) =>
  fulfillmentTypeTextMap[value]

export const getProductStatusText = (value: CoffeeProductStatus) => productStatusTextMap[value]

export const getProductStatusTag = (value: CoffeeProductStatus) => productStatusTagMap[value]

export const getOrderStatusText = (value: CoffeeOrderStatus) => orderStatusTextMap[value]

export const getOrderStatusTag = (value: CoffeeOrderStatus) => orderStatusTagMap[value]

export const getPaymentStatusText = (value: CoffeePaymentStatus) => paymentStatusTextMap[value]

export const getRefundStatusText = (value: CoffeeOrderRefundStatus) => refundStatusTextMap[value]

export const getRefundRecordStatusText = (value: CoffeeRefundStatus) =>
  refundRecordStatusTextMap[value]

export const getSpecSelectionModeText = (value: CoffeeSpecSelectionMode) =>
  specSelectionModeTextMap[value]
