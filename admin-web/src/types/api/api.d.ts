/**
 * API 接口类型定义模块
 *
 * 提供所有后端接口的类型定义
 *
 * ## 主要功能
 *
 * - 通用类型（分页参数、响应结构等）
 * - 认证类型（登录、用户信息等）
 * - 系统管理类型（用户、角色等）
 * - 全局命名空间声明
 *
 * ## 使用场景
 *
 * - API 请求参数类型约束
 * - API 响应数据类型定义
 * - 接口文档类型同步
 *
 * ## 注意事项
 *
 * - 在 .vue 文件使用需要在 eslint.config.mjs 中配置 globals: { Api: 'readonly' }
 * - 使用全局命名空间，无需导入即可使用
 *
 * ## 使用方式
 *
 * ```typescript
 * const params: Api.Auth.LoginParams = { userName: 'admin', password: '123456' }
 * const response: Api.Auth.UserInfo = await fetchUserInfo()
 * ```
 *
 * @module types/api/api
 * @author Art Design Pro Team
 */

declare namespace Api {
  /** 通用类型 */
  namespace Common {
    /** 分页参数 */
    interface PaginationParams {
      /** 当前页码 */
      current: number
      /** 每页条数 */
      size: number
      /** 总条数 */
      total: number
    }

    /** 通用搜索参数 */
    type CommonSearchParams = Pick<PaginationParams, 'current' | 'size'>

    /** 分页响应基础结构 */
    interface PaginatedResponse<T = any> {
      records: T[]
      current: number
      size: number
      total: number
    }

    /** 启用状态 */
    type EnableStatus = '1' | '2'
  }

  /** 咖啡门店运营 */
  namespace Coffee {
    type StoreStatus = import('../../../shared-contracts/src/enums').CoffeeStoreStatus
    type SpecSelectionMode = import('../../../shared-contracts/src/enums').CoffeeSpecSelectionMode
    type ProductStatus = import('../../../shared-contracts/src/enums').CoffeeProductStatus
    type OrderFulfillmentType = import('../../../shared-contracts/src/enums').CoffeeOrderFulfillmentType
    type OrderStatus = import('../../../shared-contracts/src/enums').CoffeeOrderStatus
    type PaymentMethod = import('../../../shared-contracts/src/enums').CoffeePaymentMethod
    type PaymentStatus = import('../../../shared-contracts/src/enums').CoffeePaymentStatus
    type OrderRefundStatus = import('../../../shared-contracts/src/enums').CoffeeOrderRefundStatus
    type RefundStatus = import('../../../shared-contracts/src/enums').CoffeeRefundStatus
    type StatusLogType = import('../../../shared-contracts/src/enums').CoffeeStatusLogType

    type PagedResponse<T> = import('../../../shared-contracts/src/contracts').PagedResponse<T>
    type StoreSummary = import('../../../shared-contracts/src/contracts').CoffeeStoreSummary
    type StoreTableSummary = import('../../../shared-contracts/src/contracts').CoffeeStoreTableSummary
    type CategorySummary = import('../../../shared-contracts/src/contracts').CoffeeCategorySummary
    type UpsertCategoryRequest = import('../../../shared-contracts/src/contracts').UpsertCoffeeCategoryRequest
    type SpecItemSummary = import('../../../shared-contracts/src/contracts').CoffeeSpecItemSummary
    type SpecGroupSummary = import('../../../shared-contracts/src/contracts').CoffeeSpecGroupSummary
    type UpsertSpecGroupRequest = import('../../../shared-contracts/src/contracts').UpsertCoffeeSpecGroupRequest
    type ProductSpecBindingSummary =
      import('../../../shared-contracts/src/contracts').CoffeeProductSpecBindingSummary
    type ProductSummary = import('../../../shared-contracts/src/contracts').CoffeeProductSummary
    type UpsertProductRequest = import('../../../shared-contracts/src/contracts').UpsertCoffeeProductRequest
    type CashierCatalogSummary =
      import('../../../shared-contracts/src/contracts').CoffeeCashierCatalogSummary
    type OrderItemPricePreview =
      import('../../../shared-contracts/src/contracts').CoffeeOrderItemPricePreview
    type PreviewOrderRequest = import('../../../shared-contracts/src/contracts').PreviewCoffeeOrderRequest
    type OrderPricePreview = import('../../../shared-contracts/src/contracts').CoffeeOrderPricePreview
    type CreateOrderRequest = import('../../../shared-contracts/src/contracts').CreateCoffeeOrderRequest
    type OrderItemSummary = import('../../../shared-contracts/src/contracts').CoffeeOrderItemSummary
    type PaymentRecordSummary = import('../../../shared-contracts/src/contracts').CoffeePaymentRecordSummary
    type RefundRecordSummary = import('../../../shared-contracts/src/contracts').CoffeeRefundRecordSummary
    type StatusLogSummary = import('../../../shared-contracts/src/contracts').CoffeeStatusLogSummary
    type OrderSummary = import('../../../shared-contracts/src/contracts').CoffeeOrderSummary
    type QueueSummary = import('../../../shared-contracts/src/contracts').CoffeeQueueSummary
    type UpdateOrderStatusRequest =
      import('../../../shared-contracts/src/contracts').UpdateCoffeeOrderStatusRequest
    type CreateRefundRequest = import('../../../shared-contracts/src/contracts').CreateCoffeeRefundRequest
    type OperationsOverview =
      import('../../../shared-contracts/src/contracts').CoffeeOperationsOverview
    type UploadSignatureSummary = import('../../../shared-contracts/src/contracts').UploadSignatureSummary
    type CreateUploadSignatureRequest =
      import('../../../shared-contracts/src/contracts').CreateUploadSignatureRequest
  }

  /** 认证类型 */
  namespace Auth {
    /** 登录参数 */
    interface LoginParams {
      userName: string
      password: string
    }

    /** 登录响应 */
    interface LoginResponse {
      token: string
      refreshToken: string
    }

    /** 用户信息 */
    interface UserInfo {
      buttons: string[]
      roles: string[]
      userId: number
      userName: string
      email: string
      avatar?: string
    }
  }

  /** 系统管理类型 */
  namespace SystemManage {
    /** 用户列表 */
    type UserList = Api.Common.PaginatedResponse<UserListItem>

    /** 用户列表项 */
    interface UserListItem {
      id: number
      avatar: string
      status: string
      userName: string
      userGender: string
      nickName: string
      userPhone: string
      userEmail: string
      userRoles: string[]
      createBy: string
      createTime: string
      updateBy: string
      updateTime: string
    }

    /** 用户搜索参数 */
    type UserSearchParams = Partial<
      Pick<UserListItem, 'id' | 'userName' | 'userGender' | 'userPhone' | 'userEmail' | 'status'> &
        Api.Common.CommonSearchParams
    >

    /** 角色列表 */
    type RoleList = Api.Common.PaginatedResponse<RoleListItem>

    /** 角色列表项 */
    interface RoleListItem {
      roleId: number
      roleName: string
      roleCode: string
      description: string
      enabled: boolean
      createTime: string
    }

    /** 角色搜索参数 */
    type RoleSearchParams = Partial<
      Pick<RoleListItem, 'roleId' | 'roleName' | 'roleCode' | 'description' | 'enabled'> &
        Api.Common.CommonSearchParams
    >
  }

  /** 家长端运营后台类型 */
  namespace ParentOps {
    /** 通用列表项 */
    interface DomainListItem {
      id: string | number
      [key: string]: any
    }

    /** 通用分页响应 */
    type DomainListResponse<T = DomainListItem> = Api.Common.PaginatedResponse<T>

    /** 通用搜索参数 */
    interface DomainSearchParams extends Api.Common.CommonSearchParams {
      keyword?: string
      status?: string
      category?: string
      seasonId?: string | number
      classId?: string | number
      teacherId?: string | number
      studentId?: string | number
      parentId?: string | number
      startDate?: string
      endDate?: string
      [key: string]: any
    }

    /** 页面概览响应 */
    interface DomainOverview {
      [key: string]: string | number | boolean | null | undefined
    }

    /** 详情响应 */
    interface DomainDetail {
      id: string | number
      [key: string]: any
    }

    /** 批量或单项动作请求 */
    interface DomainActionPayload {
      id?: string | number
      ids?: Array<string | number>
      remark?: string
      status?: string
      [key: string]: any
    }
  }
}

declare module '../../../shared-contracts/src/contracts' {
  export interface PaginationQuery {
    current?: number
    size?: number
  }
}
