export const parentOpsRoutes = [
  {
    path: "/parent-ops",
    name: "ParentOps",
    component: "/index/index",
    meta: {
      title: "menus.parentOps.title",
      icon: "ri:parent-line",
      roles: ["R_SUPER", "R_ADMIN"],
    },
    children: [
      {
        path: "bindings",
        name: "ParentOpsBindings",
        component: "/parent-ops/bindings",
        meta: {
          title: "menus.parentOps.bindings",
          icon: "ri:links-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "同步", authMark: "sync" },
            { title: "编辑", authMark: "edit" },
            { title: "解绑", authMark: "unbind" },
          ],
        },
      },
      {
        path: "school-roster",
        name: "ParentOpsSchoolRoster",
        component: "/parent-ops/school-roster",
        meta: {
          title: "menus.parentOps.schoolRoster",
          icon: "ri:team-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "分班", authMark: "assign" },
            { title: "编辑", authMark: "edit" },
            { title: "归档", authMark: "archive" },
          ],
        },
      },
      {
        path: "seasons-tasks",
        name: "ParentOpsSeasonsTasks",
        component: "/parent-ops/seasons-tasks",
        meta: {
          title: "menus.parentOps.seasonsTasks",
          icon: "ri:trophy-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "编辑", authMark: "edit" },
            { title: "发布", authMark: "publish" },
            { title: "关闭", authMark: "close" },
          ],
        },
      },
      {
        path: "review-settlement",
        name: "ParentOpsReviewSettlement",
        component: "/parent-ops/review-settlement",
        meta: {
          title: "menus.parentOps.reviewSettlement",
          icon: "ri:checkbox-multiple-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "通过", authMark: "approve" },
            { title: "驳回", authMark: "reject" },
            { title: "结算", authMark: "settle" },
          ],
        },
      },
      {
        path: "class-social",
        name: "ParentOpsClassSocial",
        component: "/parent-ops/class-social",
        meta: {
          title: "menus.parentOps.classSocial",
          icon: "ri:chat-4-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "发布", authMark: "publish" },
            { title: "置顶", authMark: "pin" },
            { title: "删除", authMark: "delete" },
          ],
        },
      },
      {
        path: "rankings",
        name: "ParentOpsRankings",
        component: "/parent-ops/rankings",
        meta: {
          title: "menus.parentOps.rankings",
          icon: "ri:bar-chart-grouped-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "发布", authMark: "publish" },
            { title: "导出", authMark: "export" },
            { title: "重算", authMark: "reset" },
          ],
        },
      },
      {
        path: "knowledge",
        name: "ParentOpsKnowledge",
        component: "/parent-ops/knowledge",
        meta: {
          title: "menus.parentOps.knowledge",
          icon: "ri:book-open-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "编辑", authMark: "edit" },
            { title: "发布", authMark: "publish" },
            { title: "下架", authMark: "offline" },
          ],
        },
      },
      {
        path: "mall-redemptions",
        name: "ParentOpsMallRedemptions",
        component: "/parent-ops/mall-redemptions",
        meta: {
          title: "menus.parentOps.mallRedemptions",
          icon: "ri:gift-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "发货", authMark: "deliver" },
            { title: "退款", authMark: "refund" },
          ],
        },
      },
      {
        path: "notifications",
        name: "ParentOpsNotifications",
        component: "/parent-ops/notifications",
        meta: {
          title: "menus.parentOps.notifications",
          icon: "ri:notification-4-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "发送", authMark: "publish" },
            { title: "撤回", authMark: "revoke" },
          ],
        },
      },
      {
        path: "runtime-status",
        name: "ParentOpsRuntimeStatus",
        component: "/parent-ops/runtime-status",
        meta: {
          title: "menus.parentOps.runtimeStatus",
          icon: "ri:pulse-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "刷新", authMark: "refresh" },
            { title: "导出", authMark: "export" },
            { title: "恢复", authMark: "recover" },
          ],
        },
      },
    ],
  },
  {
    path: "/coffee-ops",
    name: "CoffeeOps",
    component: "/index/index",
    meta: {
      title: "menus.coffeeOps.title",
      icon: "ri:cup-line",
      roles: ["R_SUPER", "R_ADMIN"],
    },
    children: [
      {
        path: "cashier",
        name: "CoffeeCashier",
        component: "/coffee-ops/cashier",
        meta: {
          title: "menus.coffeeOps.cashier",
          icon: "ri:shopping-bag-3-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "下单", authMark: "create" },
            { title: "支付", authMark: "pay" },
            { title: "退款", authMark: "refund" },
          ],
        },
      },
      {
        path: "order-queue",
        name: "CoffeeOrderQueue",
        component: "/coffee-ops/order-queue",
        meta: {
          title: "menus.coffeeOps.orderQueue",
          icon: "ri:timer-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "开始制作", authMark: "start" },
            { title: "完成出餐", authMark: "complete" },
            { title: "刷新", authMark: "refresh" },
          ],
        },
      },
      {
        path: "orders",
        name: "CoffeeOrders",
        component: "/coffee-ops/orders",
        meta: {
          title: "menus.coffeeOps.orders",
          icon: "ri:file-list-3-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "退款", authMark: "refund" },
            { title: "详情", authMark: "detail" },
          ],
        },
      },
      {
        path: "categories",
        name: "CoffeeCategories",
        component: "/coffee-ops/categories",
        meta: {
          title: "menus.coffeeOps.categories",
          icon: "ri:layout-grid-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "编辑", authMark: "edit" },
            { title: "删除", authMark: "delete" },
          ],
        },
      },
      {
        path: "products",
        name: "CoffeeProducts",
        component: "/coffee-ops/products",
        meta: {
          title: "menus.coffeeOps.products",
          icon: "ri:cake-3-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "编辑", authMark: "edit" },
            { title: "上下架", authMark: "publish" },
            { title: "库存", authMark: "stock" },
          ],
        },
      },
      {
        path: "spec-groups",
        name: "CoffeeSpecGroups",
        component: "/coffee-ops/spec-groups",
        meta: {
          title: "menus.coffeeOps.specGroups",
          icon: "ri:settings-3-line",
          keepAlive: true,
          authList: [
            { title: "查看", authMark: "view" },
            { title: "新建", authMark: "create" },
            { title: "编辑", authMark: "edit" },
            { title: "删除", authMark: "delete" },
          ],
        },
      },
    ],
  },
];
