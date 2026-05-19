<template>
  <div class="art-full-height coffee-orders-page">
    <ArtSearchBar
      v-model="searchForm"
      :items="searchItems"
      :showExpand="false"
      @search="handleSearch"
      @reset="handleReset"
    />

    <ElCard class="art-table-card mt-4">
      <ArtTableHeader v-model:columns="columnChecks" :loading="loading" @refresh="refreshData" />

      <ArtTable
        :loading="loading"
        :data="data"
        :columns="columns"
        :pagination="pagination"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <OrderDetailDialog v-model:visible="detailVisible" :order="currentOrder" />

    <ElDialog v-model="refundVisible" width="520px" align-center title="虚拟退款">
      <ElForm ref="refundFormRef" :model="refundForm" :rules="refundRules" label-width="100px">
        <ElFormItem label="退款金额" prop="refundAmount">
          <ElInput v-model.trim="refundForm.refundAmount" placeholder="留空则按后端默认处理" />
        </ElFormItem>
        <ElFormItem label="退款原因" prop="reason">
          <ElInput v-model.trim="refundForm.reason" type="textarea" :rows="3" maxlength="255" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="refundVisible = false">取消</ElButton>
        <ElButton type="primary" :loading="refundLoading" @click="handleRefundSubmit">确认退款</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import type { FormInstance, FormRules } from 'element-plus'
  import { ElTag } from 'element-plus'
  import ArtButtonTable from '@/components/core/forms/art-button-table/index.vue'
  import { useTable } from '@/hooks/core/useTable'
  import { fetchCoffeeOrderDetail } from '@/api/coffee'
  import { submitAdminCoffeeAction, fetchAdminCoffeeList } from '@/api/coffee-admin'
  import OrderDetailDialog from '../shared/OrderDetailDialog.vue'
  import {
    formatCurrency,
    getFulfillmentTypeText,
    getOrderStatusTag,
    getOrderStatusText,
    getPaymentStatusText,
    getRefundStatusText
  } from '../shared/coffee-utils'

  defineOptions({ name: 'CoffeeOrders' })

  interface OrderRow {
    id: string
    orderNo: string
    pickupCode: string
    fulfillmentType: Api.Coffee.OrderFulfillmentType
    tableNo: string
    itemCount: number
    totalAmount: string
    paymentStatus: Api.Coffee.PaymentStatus
    refundStatus: Api.Coffee.OrderRefundStatus
    status: Api.Coffee.OrderStatus
    placedAt: string
  }

  const domain = 'coffee-orders'
  const searchForm = ref({
    keyword: undefined,
    status: undefined,
    refundStatus: undefined,
    fulfillmentType: undefined
  })
  const detailVisible = ref(false)
  const refundVisible = ref(false)
  const currentOrder = ref<Api.Coffee.OrderSummary | null>(null)
  const refundLoading = ref(false)
  const currentRefundId = ref('')
  const refundFormRef = ref<FormInstance>()
  const refundForm = reactive({
    refundAmount: '',
    reason: ''
  })

  const refundRules: FormRules = {
    reason: [{ required: true, message: '请输入退款原因', trigger: 'blur' }]
  }

  const searchItems = computed(() => [
    {
      label: '关键词',
      key: 'keyword',
      type: 'input',
      props: { clearable: true, placeholder: '搜索订单号/取餐号' }
    },
    {
      label: '订单状态',
      key: 'status',
      type: 'select',
      props: {
        clearable: true,
        placeholder: '全部状态',
        options: [
          { label: '待制作', value: 'WAITING_PREPARATION' },
          { label: '制作中', value: 'PREPARING' },
          { label: '已完成', value: 'COMPLETED' },
          { label: '已退款', value: 'REFUNDED' }
        ]
      }
    },
    {
      label: '退款状态',
      key: 'refundStatus',
      type: 'select',
      props: {
        clearable: true,
        placeholder: '全部退款状态',
        options: [
          { label: '无退款', value: 'NONE' },
          { label: '部分退款', value: 'PARTIAL' },
          { label: '全额退款', value: 'FULL' }
        ]
      }
    },
    {
      label: '履约方式',
      key: 'fulfillmentType',
      type: 'select',
      props: {
        clearable: true,
        placeholder: '全部方式',
        options: [
          { label: '堂食', value: 'DINE_IN' },
          { label: '外带', value: 'TAKEAWAY' }
        ]
      }
    }
  ])

  const {
    columns,
    columnChecks,
    data,
    loading,
    pagination,
    searchParams,
    getData,
    resetSearchParams,
    handleSizeChange,
    handleCurrentChange,
    refreshData
  } = useTable({
    core: {
      apiFn: (params: Record<string, unknown>) =>
        fetchAdminCoffeeList<OrderRow>(domain, {
          current: Number(params.current) || 1,
          size: Number(params.size) || 20,
          keyword: String(params.keyword ?? ''),
          status: String(params.status ?? ''),
          refundStatus: String(params.refundStatus ?? ''),
          fulfillmentType: String(params.fulfillmentType ?? '')
        }),
      apiParams: {
        current: 1,
        size: 20,
        keyword: '',
        status: '',
        refundStatus: '',
        fulfillmentType: ''
      },
      columnsFactory: () => [
        { type: 'index', label: '序号', width: 70 },
        { prop: 'orderNo', label: '订单号', minWidth: 160 },
        { prop: 'pickupCode', label: '取餐号', width: 100 },
        {
          prop: 'fulfillmentType',
          label: '履约方式',
          width: 100,
          formatter: (row: OrderRow) => getFulfillmentTypeText(row.fulfillmentType)
        },
        { prop: 'tableNo', label: '桌号', width: 90 },
        { prop: 'itemCount', label: '件数', width: 80 },
        {
          prop: 'totalAmount',
          label: '订单金额',
          width: 110,
          formatter: (row: OrderRow) => formatCurrency(row.totalAmount)
        },
        {
          prop: 'status',
          label: '订单状态',
          width: 110,
          formatter: (row: OrderRow) =>
            h(ElTag, { type: getOrderStatusTag(row.status) }, () => getOrderStatusText(row.status))
        },
        {
          prop: 'paymentStatus',
          label: '支付状态',
          width: 120,
          formatter: (row: OrderRow) => getPaymentStatusText(row.paymentStatus)
        },
        {
          prop: 'refundStatus',
          label: '退款状态',
          width: 120,
          formatter: (row: OrderRow) => getRefundStatusText(row.refundStatus)
        },
        { prop: 'placedAt', label: '下单时间', minWidth: 180 },
        {
          prop: 'operation',
          label: '操作',
          width: 120,
          fixed: 'right',
          formatter: (row: OrderRow) =>
            h('div', [
              h(ArtButtonTable, { type: 'view', onClick: () => openDetail(row.id) }),
              h(ArtButtonTable, { type: 'delete', icon: 'ri:refund-2-line', onClick: () => openRefund(row.id) })
            ])
        }
      ]
    }
  })

  const handleSearch = async () => {
    Object.assign(searchParams, {
      keyword: searchForm.value.keyword || '',
      status: searchForm.value.status || '',
      refundStatus: searchForm.value.refundStatus || '',
      fulfillmentType: searchForm.value.fulfillmentType || '',
      current: 1
    })
    await getData()
  }

  const handleReset = async () => {
    searchForm.value.keyword = undefined
    searchForm.value.status = undefined
    searchForm.value.refundStatus = undefined
    searchForm.value.fulfillmentType = undefined
    await resetSearchParams()
  }

  const openDetail = async (id: string) => {
    currentOrder.value = await fetchCoffeeOrderDetail(id)
    detailVisible.value = true
  }

  const openRefund = (id: string) => {
    currentRefundId.value = id
    refundForm.refundAmount = ''
    refundForm.reason = ''
    refundVisible.value = true
    nextTick(() => refundFormRef.value?.clearValidate())
  }

  const handleRefundSubmit = async () => {
    if (!refundFormRef.value) return
    const valid = await refundFormRef.value.validate().catch(() => false)
    if (!valid) return

    refundLoading.value = true
    try {
      await submitAdminCoffeeAction(domain, 'refund', {
        id: currentRefundId.value,
        refundAmount: refundForm.refundAmount || undefined,
        remark: refundForm.reason
      })
      refundVisible.value = false
      await refreshData()
    } finally {
      refundLoading.value = false
    }
  }
</script>
