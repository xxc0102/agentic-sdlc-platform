import request from '@/utils/http'
import type {
  CoffeeCashierCatalogSummary,
  CoffeeOperationsOverview,
  CoffeeOrderPricePreview,
  CoffeeOrderSummary,
  CoffeeQueueSummary,
  CoffeeStatusLogSummary,
  CoffeeCategorySummary,
  CoffeeProductSummary,
  CoffeeSpecGroupSummary,
  CreateCoffeeOrderRequest,
  CreateCoffeeRefundRequest,
  PagedResponse,
  PreviewCoffeeOrderRequest,
  UpdateCoffeeOrderStatusRequest,
  UpsertCoffeeCategoryRequest,
  UpsertCoffeeProductRequest,
  UpsertCoffeeSpecGroupRequest,
  UploadSignatureSummary,
  CreateUploadSignatureRequest
} from '../../../shared-contracts/src/contracts'

export interface CoffeeListQuery {
  keyword?: string
  status?: string
  page?: number
  pageSize?: number
  sortBy?: string
  sortDir?: 'ASC' | 'DESC'
}

export interface CoffeeProductListQuery extends CoffeeListQuery {
  categoryId?: string
}

export interface CoffeeOrderListQuery extends CoffeeListQuery {
  refundStatus?: string
  fulfillmentType?: string
}

export interface CoffeeStatusLogListQuery extends CoffeeListQuery {
  orderId?: string
  logType?: string
}

export interface RemoveResult {
  categoryId?: string
  productId?: string
  specGroupId?: string
  deleted: boolean
}

const coffeeUrl = (path: string) => `/api/coffee${path}`

export function fetchCoffeeOverview() {
  return request.get<CoffeeOperationsOverview>({
    url: coffeeUrl('/overview')
  })
}

export function fetchCoffeeCashierCatalog() {
  return request.get<CoffeeCashierCatalogSummary>({
    url: coffeeUrl('/cashier/catalog')
  })
}

export function fetchCoffeeOrderPreview(data: PreviewCoffeeOrderRequest) {
  return request.post<CoffeeOrderPricePreview>({
    url: coffeeUrl('/orders/preview'),
    data
  })
}

export function fetchCreateCoffeeOrder(data: CreateCoffeeOrderRequest) {
  return request.post<CoffeeOrderSummary>({
    url: coffeeUrl('/orders'),
    data
  })
}

export function fetchCoffeeOrderQueue(params?: { keyword?: string }) {
  return request.get<CoffeeQueueSummary>({
    url: coffeeUrl('/orders/queue'),
    params
  })
}

export function fetchCoffeeOrders(params: CoffeeOrderListQuery) {
  return request.get<PagedResponse<CoffeeOrderSummary>>({
    url: coffeeUrl('/orders'),
    params
  })
}

export function fetchCoffeeOrderDetail(orderId: string) {
  return request.get<CoffeeOrderSummary>({
    url: coffeeUrl(`/orders/${orderId}`)
  })
}

export function fetchUpdateCoffeeOrderStatus(data: UpdateCoffeeOrderStatusRequest) {
  return request.post<CoffeeOrderSummary>({
    url: coffeeUrl('/orders/status'),
    data,
    showSuccessMessage: true
  })
}

export function fetchRefundCoffeeOrder(data: CreateCoffeeRefundRequest) {
  return request.post<CoffeeOrderSummary>({
    url: coffeeUrl('/orders/refund'),
    data,
    showSuccessMessage: true
  })
}

export function fetchCoffeeCategories(params: CoffeeListQuery) {
  return request.get<PagedResponse<CoffeeCategorySummary>>({
    url: coffeeUrl('/categories'),
    params
  })
}

export function fetchUpsertCoffeeCategory(data: UpsertCoffeeCategoryRequest) {
  return request.post<CoffeeCategorySummary>({
    url: coffeeUrl('/categories'),
    data,
    showSuccessMessage: true
  })
}

export function fetchDeleteCoffeeCategory(categoryId: string) {
  return request.del<RemoveResult>({
    url: coffeeUrl(`/categories/${categoryId}`),
    showSuccessMessage: true
  })
}

export function fetchCoffeeSpecGroups(params: CoffeeListQuery) {
  return request.get<PagedResponse<CoffeeSpecGroupSummary>>({
    url: coffeeUrl('/spec-groups'),
    params
  })
}

export function fetchUpsertCoffeeSpecGroup(data: UpsertCoffeeSpecGroupRequest) {
  return request.post<CoffeeSpecGroupSummary>({
    url: coffeeUrl('/spec-groups'),
    data,
    showSuccessMessage: true
  })
}

export function fetchDeleteCoffeeSpecGroup(specGroupId: string) {
  return request.del<RemoveResult>({
    url: coffeeUrl(`/spec-groups/${specGroupId}`),
    showSuccessMessage: true
  })
}

export function fetchCoffeeProducts(params: CoffeeProductListQuery) {
  return request.get<PagedResponse<CoffeeProductSummary>>({
    url: coffeeUrl('/products'),
    params
  })
}

export function fetchUpsertCoffeeProduct(data: UpsertCoffeeProductRequest) {
  return request.post<CoffeeProductSummary>({
    url: coffeeUrl('/products'),
    data,
    showSuccessMessage: true
  })
}

export function fetchDeleteCoffeeProduct(productId: string) {
  return request.del<RemoveResult>({
    url: coffeeUrl(`/products/${productId}`),
    showSuccessMessage: true
  })
}

export function fetchCoffeeStatusLogs(params: CoffeeStatusLogListQuery) {
  return request.get<PagedResponse<CoffeeStatusLogSummary>>({
    url: coffeeUrl('/status-logs'),
    params
  })
}

export function fetchUploadSignature(data: CreateUploadSignatureRequest) {
  return request.post<UploadSignatureSummary>({
    url: '/auth/uploads/sign',
    data,
    baseURL: ''
  })
}
