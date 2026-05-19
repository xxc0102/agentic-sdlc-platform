import { AppRouteRecord } from '@/types/router'

export const coffeeOpsRoutes: AppRouteRecord = {
  path: '/coffee-ops',
  name: 'CoffeeOps',
  component: '/index/index',
  meta: {
    title: 'menus.coffeeOps.title',
    icon: 'ri:cup-line',
    roles: ['R_SUPER', 'R_ADMIN']
  },
  children: [
    {
      path: 'cashier',
      name: 'CoffeeCashier',
      component: '/coffee-ops/cashier',
      meta: {
        title: 'menus.coffeeOps.cashier',
        icon: 'ri:shopping-bag-3-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '下单', authMark: 'create' },
          { title: '支付', authMark: 'pay' },
          { title: '退款', authMark: 'refund' }
        ]
      }
    },
    {
      path: 'order-queue',
      name: 'CoffeeOrderQueue',
      component: '/coffee-ops/order-queue',
      meta: {
        title: 'menus.coffeeOps.orderQueue',
        icon: 'ri:timer-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '开始制作', authMark: 'start' },
          { title: '完成出餐', authMark: 'complete' },
          { title: '刷新', authMark: 'refresh' }
        ]
      }
    },
    {
      path: 'orders',
      name: 'CoffeeOrders',
      component: '/coffee-ops/orders',
      meta: {
        title: 'menus.coffeeOps.orders',
        icon: 'ri:file-list-3-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '退款', authMark: 'refund' },
          { title: '详情', authMark: 'detail' }
        ]
      }
    },
    {
      path: 'categories',
      name: 'CoffeeCategories',
      component: '/coffee-ops/categories',
      meta: {
        title: 'menus.coffeeOps.categories',
        icon: 'ri:layout-grid-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '新建', authMark: 'create' },
          { title: '编辑', authMark: 'edit' },
          { title: '删除', authMark: 'delete' }
        ]
      }
    },
    {
      path: 'products',
      name: 'CoffeeProducts',
      component: '/coffee-ops/products',
      meta: {
        title: 'menus.coffeeOps.products',
        icon: 'ri:cake-3-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '新建', authMark: 'create' },
          { title: '编辑', authMark: 'edit' },
          { title: '上下架', authMark: 'publish' },
          { title: '库存', authMark: 'stock' }
        ]
      }
    },
    {
      path: 'spec-groups',
      name: 'CoffeeSpecGroups',
      component: '/coffee-ops/spec-groups',
      meta: {
        title: 'menus.coffeeOps.specGroups',
        icon: 'ri:settings-3-line',
        keepAlive: true,
        authList: [
          { title: '查看', authMark: 'view' },
          { title: '新建', authMark: 'create' },
          { title: '编辑', authMark: 'edit' },
          { title: '删除', authMark: 'delete' }
        ]
      }
    }
  ]
}
