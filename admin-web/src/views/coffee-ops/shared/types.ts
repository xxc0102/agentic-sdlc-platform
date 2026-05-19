export interface CartSelection {
  specGroupId: string
  specGroupName: string
  itemId: string
  itemName: string
  priceDelta: string
}

export interface CartItem {
  productId: string
  productName: string
  productCode: string
  basePrice: string
  quantity: number
  remark?: string
  specItemIds: string[]
  selections: CartSelection[]
}

export interface CategorySearchForm {
  keyword?: string
  status?: string
}

export interface ProductSearchForm extends CategorySearchForm {
  categoryId?: string
}

export interface OrderSearchForm {
  keyword?: string
  status?: Api.Coffee.OrderStatus | ''
  refundStatus?: Api.Coffee.OrderRefundStatus | ''
  fulfillmentType?: Api.Coffee.OrderFulfillmentType | ''
}
