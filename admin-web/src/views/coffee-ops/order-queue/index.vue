<template>
  <div class="art-full-height coffee-order-queue-page">
    <section class="rounded-3xl bg-[linear-gradient(135deg,#fef7ec_0%,#ffffff_45%,#eff8ff_100%)] p-6 shadow-sm">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 class="text-3xl font-semibold text-g-900">订单队列</h1>
          <p class="mt-2 text-sm text-g-600">待制作、制作中、已完成三栏实时流转，支持搜索和刷新。</p>
        </div>
        <ElSpace wrap>
          <ElInput
            v-model.trim="keyword"
            clearable
            placeholder="搜索订单号/取餐号"
            style="width: 240px"
            @keyup.enter="loadQueue"
          />
          <ElButton type="primary" v-auth="'refresh'" @click="loadQueue" v-ripple>刷新</ElButton>
        </ElSpace>
      </div>
    </section>

    <ElRow :gutter="16" class="mt-4 h-[calc(100%-132px)]">
      <ElCol v-for="column in columns" :key="column.key" :span="8" class="h-full">
        <ElCard class="h-full">
          <template #header>
            <div class="flex items-center justify-between">
              <div class="font-medium">{{ column.title }}</div>
              <ElTag :type="column.tagType">{{ column.list.length }}</ElTag>
            </div>
          </template>

          <ElScrollbar height="100%">
            <div class="space-y-3 pr-2">
              <div
                v-for="order in column.list"
                :key="order.orderId"
                class="rounded-2xl border border-[var(--el-border-color-light)] bg-[var(--el-fill-color-blank)] p-4"
              >
                <div class="flex items-start justify-between gap-4">
                  <div>
                    <div class="font-semibold text-g-900">{{ order.pickupCode }}</div>
                    <div class="mt-1 text-sm text-g-500">{{ order.orderNo }}</div>
                  </div>
                  <ElTag effect="plain">{{ getFulfillmentTypeText(order.fulfillmentType) }}</ElTag>
                </div>
                <div class="mt-3 grid grid-cols-2 gap-2 text-sm text-g-600">
                  <div>桌号：{{ order.tableNo || '--' }}</div>
                  <div>件数：{{ order.itemCount }}</div>
                  <div>金额：{{ formatCurrency(order.totalAmount) }}</div>
                  <div>时间：{{ formatDateTime(order.placedAt) }}</div>
                </div>
                <div class="mt-3 flex flex-wrap gap-2">
                  <ElTag v-for="item in order.items" :key="item.orderItemId" effect="plain">
                    {{ item.productName }} x{{ item.quantity }}
                  </ElTag>
                </div>
                <div class="mt-4 flex justify-end gap-2">
                  <ElButton text @click="openDetail(order.orderId)">详情</ElButton>
                  <ElButton
                    v-if="column.key === 'waiting'"
                    type="primary"
                    size="small"
                    v-auth="'start'"
                    @click="updateStatus(order.orderId, 'PREPARING')"
                  >
                    开始制作
                  </ElButton>
                  <ElButton
                    v-if="column.key === 'preparing'"
                    type="success"
                    size="small"
                    v-auth="'complete'"
                    @click="updateStatus(order.orderId, 'COMPLETED')"
                  >
                    完成出餐
                  </ElButton>
                </div>
              </div>

              <ElEmpty v-if="!column.list.length && !loading" :description="`暂无${column.title}`" :image-size="100" />
            </div>
          </ElScrollbar>
        </ElCard>
      </ElCol>
    </ElRow>

    <OrderDetailDialog v-model:visible="detailVisible" :order="currentOrder" />
  </div>
</template>

<script setup lang="ts">
  import { fetchCoffeeOrderDetail, fetchCoffeeOrderQueue, fetchUpdateCoffeeOrderStatus } from '@/api/coffee'
  import OrderDetailDialog from '../shared/OrderDetailDialog.vue'
  import {
    getFulfillmentTypeText,
    formatCurrency,
    formatDateTime
  } from '../shared/coffee-utils'

  defineOptions({ name: 'CoffeeOrderQueue' })

  const keyword = ref('')
  const loading = ref(false)
  const queue = ref<Api.Coffee.QueueSummary>({
    waiting: [],
    preparing: [],
    completed: []
  })
  const detailVisible = ref(false)
  const currentOrder = ref<Api.Coffee.OrderSummary | null>(null)

  const columns = computed(() => [
    {
      key: 'waiting',
      title: '待制作',
      list: queue.value.waiting,
      tagType: 'warning' as const
    },
    {
      key: 'preparing',
      title: '制作中',
      list: queue.value.preparing,
      tagType: 'primary' as const
    },
    {
      key: 'completed',
      title: '已完成',
      list: queue.value.completed,
      tagType: 'success' as const
    }
  ])

  const loadQueue = async () => {
    loading.value = true
    try {
      queue.value = await fetchCoffeeOrderQueue({
        keyword: keyword.value || undefined
      })
    } finally {
      loading.value = false
    }
  }

  const openDetail = async (orderId: string) => {
    currentOrder.value = await fetchCoffeeOrderDetail(orderId)
    detailVisible.value = true
  }

  const updateStatus = async (
    orderId: string,
    status: Api.Coffee.UpdateOrderStatusRequest['status']
  ) => {
    await fetchUpdateCoffeeOrderStatus({
      orderId,
      status
    })
    await loadQueue()
  }

  onMounted(() => {
    loadQueue()
  })
</script>
