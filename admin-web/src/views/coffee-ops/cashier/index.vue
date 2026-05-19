<template>
  <div class="art-full-height coffee-cashier-page">
    <section class="rounded-3xl bg-[linear-gradient(135deg,#fdf4e6_0%,#ffffff_45%,#ebf8ff_100%)] p-6 shadow-sm">
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p class="text-xs uppercase tracking-[0.24em] text-g-500">Cashier Counter</p>
          <h1 class="mt-2 text-3xl font-semibold text-g-900">收银台</h1>
          <p class="mt-2 max-w-3xl text-sm leading-6 text-g-600">
            使用真实商品、真实规格和真实下单接口。支持堂食/外带、桌号选择、虚拟支付和取餐号回显。
          </p>
        </div>
        <ElSpace wrap>
          <ElTag effect="plain" type="success">{{ catalog.store.name }}</ElTag>
          <ElTag effect="plain" type="warning">今日营收 {{ formatCurrency(overview.todayRevenue) }}</ElTag>
        </ElSpace>
      </div>
    </section>

    <div class="mt-4 grid h-[calc(100%-132px)] grid-cols-[1fr_380px] gap-4">
      <ElCard class="overflow-hidden">
        <template #header>
          <div class="flex flex-wrap items-center justify-between gap-3">
            <ElTabs v-model="activeCategoryId" class="flex-1">
              <ElTabPane
                v-for="item in visibleCategories"
                :key="item.categoryId"
                :label="item.name"
                :name="item.categoryId"
              />
            </ElTabs>
            <ElInput
              v-model.trim="keyword"
              clearable
              placeholder="搜索商品"
              style="width: 220px"
            />
          </div>
        </template>

        <ElScrollbar height="100%">
          <div class="grid grid-cols-2 gap-4 pr-2 xl:grid-cols-3">
            <ElCard
              v-for="product in filteredProducts"
              :key="product.productId"
              class="product-card cursor-pointer border border-transparent transition hover:-translate-y-0.5 hover:border-[var(--el-color-primary-light-5)]"
              shadow="hover"
              @click="selectProduct(product)"
            >
              <div class="flex items-start justify-between gap-3">
                <div>
                  <div class="font-semibold text-g-900">{{ product.name }}</div>
                  <div class="mt-1 text-sm text-g-500">{{ product.categoryName }}</div>
                </div>
                <ElTag v-if="product.isRecommend" size="small" type="warning">推荐</ElTag>
              </div>
              <div class="mt-4 flex items-end justify-between">
                <div>
                  <div class="text-lg font-semibold text-theme">{{ formatCurrency(product.basePrice) }}</div>
                  <div class="text-xs text-g-500">库存 {{ product.stockQuantity }}</div>
                </div>
                <ElButton type="primary" size="small" @click.stop="selectProduct(product)" v-ripple>
                  选规格
                </ElButton>
              </div>
            </ElCard>
          </div>
          <ElEmpty v-if="!filteredProducts.length && !loading" description="暂无商品" :image-size="120" />
        </ElScrollbar>
      </ElCard>

      <ElCard class="flex h-full flex-col">
        <template #header>
          <div class="flex items-center justify-between">
            <div class="font-semibold">购物车</div>
            <ElButton text type="danger" :disabled="!cartItems.length" @click="clearCart">清空</ElButton>
          </div>
        </template>

        <div class="space-y-4">
          <ElRadioGroup v-model="fulfillmentType" size="large">
            <ElRadioButton label="DINE_IN" value="DINE_IN">堂食</ElRadioButton>
            <ElRadioButton label="TAKEAWAY" value="TAKEAWAY">外带</ElRadioButton>
          </ElRadioGroup>

          <ElSelect
            v-if="fulfillmentType === 'DINE_IN'"
            v-model="tableId"
            placeholder="请选择桌号"
            filterable
            clearable
          >
            <ElOption
              v-for="table in availableTables"
              :key="table.tableId"
              :label="`${table.code} · ${table.name}`"
              :value="table.tableId"
            />
          </ElSelect>

          <ElInput
            v-model.trim="customerNote"
            maxlength="255"
            show-word-limit
            type="textarea"
            :rows="2"
            placeholder="顾客备注"
          />
        </div>

        <ElDivider />

        <ElScrollbar class="flex-1">
          <div class="space-y-3 pr-2">
            <div
              v-for="item in cartItems"
              :key="`${item.productId}-${item.specItemIds.join('-')}-${item.remark || ''}`"
              class="rounded-2xl border border-[var(--el-border-color-light)] p-4"
            >
              <div class="flex items-start justify-between gap-3">
                <div>
                  <div class="font-medium text-g-900">{{ item.productName }}</div>
                  <div class="mt-1 text-sm text-g-500">{{ item.productCode }}</div>
                </div>
                <div class="text-right">
                  <div class="font-medium">{{ itemLineTotal(item) }}</div>
                  <div class="text-xs text-g-500">{{ formatCurrency(item.basePrice) }} / 份</div>
                </div>
              </div>

              <div v-if="item.selections.length" class="mt-3 flex flex-wrap gap-2">
                <ElTag v-for="selection in item.selections" :key="selection.itemId" effect="plain">
                  {{ selection.specGroupName }}: {{ selection.itemName }}
                </ElTag>
              </div>
              <div v-if="item.remark" class="mt-2 text-sm text-g-500">备注：{{ item.remark }}</div>

              <div class="mt-4 flex items-center justify-between">
                <ElInputNumber
                  :model-value="item.quantity"
                  :min="1"
                  :max="99"
                  size="small"
                  @change="(value) => updateQuantity(item, Number(value) || 1)"
                />
                <ElButton text type="danger" @click="removeCartItem(item)">移除</ElButton>
              </div>
            </div>
            <ElEmpty v-if="!cartItems.length" description="请先选择商品" :image-size="120" />
          </div>
        </ElScrollbar>

        <ElDivider />

        <div class="space-y-3">
          <div class="flex items-center justify-between text-sm">
            <span>商品数量</span>
            <span>{{ preview.itemCount || totalItemCount }}</span>
          </div>
          <div class="flex items-center justify-between text-sm">
            <span>规格加价</span>
            <span>{{ formatCurrency(preview.specAmount || computedSpecAmount) }}</span>
          </div>
          <div class="flex items-center justify-between text-base font-semibold">
            <span>应付总额</span>
            <span class="text-theme">{{ formatCurrency(preview.totalAmount || computedTotalAmount) }}</span>
          </div>

          <ElButton
            type="primary"
            size="large"
            :loading="submitLoading || previewLoading"
            :disabled="!cartItems.length"
            @click="submitOrder"
            v-ripple
          >
            虚拟支付并下单
          </ElButton>
        </div>
      </ElCard>
    </div>

    <SpecSelectorDialog
      v-model:visible="selectorVisible"
      :product="selectedProduct"
      @confirm="handleSpecConfirm"
    />

    <ElDialog v-model="successVisible" width="420px" align-center title="下单成功">
      <template v-if="createdOrder">
        <div class="space-y-3 text-center">
          <div class="text-4xl font-semibold text-theme">{{ createdOrder.pickupCode }}</div>
          <div class="text-g-600">订单号：{{ createdOrder.orderNo }}</div>
          <div class="text-g-600">
            {{ getFulfillmentTypeText(createdOrder.fulfillmentType) }}
            <span v-if="createdOrder.tableNo"> · 桌号 {{ createdOrder.tableNo }}</span>
          </div>
          <div class="text-g-600">实付 {{ formatCurrency(createdOrder.totalAmount) }}</div>
        </div>
      </template>
      <template #footer>
        <ElButton type="primary" @click="closeSuccess">继续收银</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import {
    fetchCoffeeCashierCatalog,
    fetchCoffeeOrderPreview,
    fetchCreateCoffeeOrder
  } from '@/api/coffee'
  import { fetchAdminCoffeeOverview } from '@/api/coffee-admin'
  import SpecSelectorDialog from '../shared/SpecSelectorDialog.vue'
  import type { CartItem } from '../shared/types'
  import {
    formatCurrency,
    getFulfillmentTypeText,
    takeFirstEnabledTableId
  } from '../shared/coffee-utils'

  defineOptions({ name: 'CoffeeCashier' })

  const loading = ref(false)
  const previewLoading = ref(false)
  const submitLoading = ref(false)
  const selectorVisible = ref(false)
  const successVisible = ref(false)
  const keyword = ref('')
  const activeCategoryId = ref('')
  const fulfillmentType = ref<Api.Coffee.OrderFulfillmentType>('DINE_IN')
  const tableId = ref('')
  const customerNote = ref('')
  const selectedProduct = ref<Api.Coffee.ProductSummary | null>(null)
  const createdOrder = ref<Api.Coffee.OrderSummary | null>(null)
  const preview = ref<Partial<Api.Coffee.OrderPricePreview>>({})
  const overview = ref<Partial<Api.Coffee.OperationsOverview>>({})
  const cartItems = ref<CartItem[]>([])
  const catalog = reactive<Api.Coffee.CashierCatalogSummary>({
    store: {
      storeId: '',
      code: '',
      name: '',
      address: '',
      status: 'ACTIVE',
      currencyCode: 'CNY',
      pickupPrefix: 'A',
      pickupSequencePadding: 3,
      createdAt: '',
      updatedAt: ''
    },
    categories: [],
    tables: [],
    products: []
  })

  const visibleCategories = computed(() =>
    catalog.categories.filter((item: Api.Coffee.CategorySummary) => item.isEnabled)
  )
  const availableTables = computed(() =>
    catalog.tables.filter((item: Api.Coffee.StoreTableSummary) => item.isActive)
  )
  const filteredProducts = computed(() =>
    catalog.products.filter((item: Api.Coffee.ProductSummary) => {
      if (item.status !== 'ACTIVE') return false
      if (activeCategoryId.value && item.categoryId !== activeCategoryId.value) return false
      if (!keyword.value) return true
      const search = keyword.value.toLowerCase()
      return item.name.toLowerCase().includes(search) || item.code.toLowerCase().includes(search)
    })
  )

  const totalItemCount = computed(() =>
    cartItems.value.reduce((sum, item: CartItem) => sum + item.quantity, 0)
  )
  const computedSpecAmount = computed(() =>
    cartItems.value
      .reduce(
        (sum, item: CartItem) =>
          sum +
          item.selections.reduce((inner, selection) => inner + Number(selection.priceDelta || 0), 0) * item.quantity,
        0
      )
      .toFixed(2)
  )
  const computedTotalAmount = computed(() =>
    cartItems.value
      .reduce((sum, item: CartItem) => {
        const unit =
          Number(item.basePrice) +
          item.selections.reduce((inner, selection) => inner + Number(selection.priceDelta || 0), 0)
        return sum + unit * item.quantity
      }, 0)
      .toFixed(2)
  )

  const orderPayload = computed<Api.Coffee.CreateOrderRequest>(() => ({
    fulfillmentType: fulfillmentType.value,
    tableId: fulfillmentType.value === 'DINE_IN' ? tableId.value || undefined : undefined,
    customerNote: customerNote.value || undefined,
    paymentMethod: 'VIRTUAL',
    items: cartItems.value.map((item: CartItem) => ({
      productId: item.productId,
      quantity: item.quantity,
      remark: item.remark,
      specItemIds: item.specItemIds
    }))
  }))

  const itemLineTotal = (item: CartItem) => {
    const unit =
      Number(item.basePrice) +
      item.selections.reduce((sum, selection) => sum + Number(selection.priceDelta || 0), 0)
    return formatCurrency((unit * item.quantity).toFixed(2))
  }

  const loadPageData = async () => {
    loading.value = true
    try {
      const [catalogData, overviewData] = await Promise.all([
        fetchCoffeeCashierCatalog(),
        fetchAdminCoffeeOverview<Api.Coffee.OperationsOverview>('coffee-orders')
      ])
      Object.assign(catalog, catalogData)
      overview.value = overviewData
      activeCategoryId.value = visibleCategories.value[0]?.categoryId || ''
      tableId.value = takeFirstEnabledTableId(catalog.tables)
    } finally {
      loading.value = false
    }
  }

  const selectProduct = (product: Api.Coffee.ProductSummary) => {
    selectedProduct.value = product
    selectorVisible.value = true
  }

  const handleSpecConfirm = ({
    product,
    specItemIds,
    selections,
    remark
  }: {
    product: Api.Coffee.ProductSummary
    specItemIds: string[]
    selections: CartItem['selections']
    remark?: string
  }) => {
    cartItems.value.push({
      productId: product.productId,
      productName: product.name,
      productCode: product.code,
      basePrice: product.basePrice,
      quantity: 1,
      remark,
      specItemIds,
      selections
    })
  }

  const removeCartItem = (target: CartItem) => {
    cartItems.value = cartItems.value.filter((item) => item !== target)
  }

  const updateQuantity = (target: CartItem, quantity: number) => {
    target.quantity = quantity
  }

  const clearCart = () => {
    cartItems.value = []
    preview.value = {}
  }

  const refreshPreview = async () => {
    if (!cartItems.value.length) {
      preview.value = {}
      return
    }
    if (fulfillmentType.value === 'DINE_IN' && !tableId.value) {
      preview.value = {}
      return
    }

    previewLoading.value = true
    try {
      preview.value = await fetchCoffeeOrderPreview(orderPayload.value)
    } catch {
      preview.value = {}
    } finally {
      previewLoading.value = false
    }
  }

  const submitOrder = async () => {
    if (!cartItems.value.length) {
      ElMessage.warning('请先选择商品')
      return
    }
    if (fulfillmentType.value === 'DINE_IN' && !tableId.value) {
      ElMessage.warning('堂食订单必须选择桌号')
      return
    }

    submitLoading.value = true
    try {
      createdOrder.value = await fetchCreateCoffeeOrder(orderPayload.value)
      successVisible.value = true
    } finally {
      submitLoading.value = false
    }
  }

  const closeSuccess = async () => {
    successVisible.value = false
    createdOrder.value = null
    cartItems.value = []
    customerNote.value = ''
    preview.value = {}
    await loadPageData()
  }

  watch(
    () => [cartItems.value, fulfillmentType.value, tableId.value],
    () => {
      refreshPreview()
    },
    { deep: true }
  )

  watch(fulfillmentType, (value) => {
    if (value === 'TAKEAWAY') {
      tableId.value = ''
    } else if (!tableId.value) {
      tableId.value = takeFirstEnabledTableId(catalog.tables)
    }
  })

  onMounted(() => {
    loadPageData()
  })
</script>
