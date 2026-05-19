<template>
  <ElDialog v-model="dialogVisible" width="920px" align-center title="订单详情">
    <template v-if="order">
      <div class="space-y-4">
        <ElDescriptions :column="2" border>
          <ElDescriptionsItem label="订单号">{{ order.orderNo }}</ElDescriptionsItem>
          <ElDescriptionsItem label="取餐号">{{ order.pickupCode }}</ElDescriptionsItem>
          <ElDescriptionsItem label="履约方式">
            {{ getFulfillmentTypeText(order.fulfillmentType) }}
          </ElDescriptionsItem>
          <ElDescriptionsItem label="桌号">{{ order.tableNo || '--' }}</ElDescriptionsItem>
          <ElDescriptionsItem label="订单状态">{{ getOrderStatusText(order.status) }}</ElDescriptionsItem>
          <ElDescriptionsItem label="支付状态">
            {{ getPaymentStatusText(order.paymentStatus) }}
          </ElDescriptionsItem>
          <ElDescriptionsItem label="退款状态">
            {{ getRefundStatusText(order.refundStatus) }}
          </ElDescriptionsItem>
          <ElDescriptionsItem label="下单时间">{{ formatDateTime(order.placedAt) }}</ElDescriptionsItem>
          <ElDescriptionsItem label="备注" :span="2">{{ order.customerNote || '--' }}</ElDescriptionsItem>
        </ElDescriptions>

        <ElCard shadow="never">
          <template #header>
            <div class="font-medium">商品明细</div>
          </template>
          <div class="space-y-3">
            <div
              v-for="item in order.items"
              :key="item.orderItemId"
              class="rounded-xl border border-[var(--el-border-color-lighter)] p-4"
            >
              <div class="flex items-center justify-between gap-4">
                <div>
                  <div class="font-medium text-g-900">{{ item.productName }}</div>
                  <div class="mt-1 text-sm text-g-500">{{ item.productCode }}</div>
                </div>
                <div class="text-right">
                  <div class="font-medium">{{ formatCurrency(item.lineTotalAmount) }}</div>
                  <div class="text-sm text-g-500">x{{ item.quantity }}</div>
                </div>
              </div>
              <div v-if="item.specSelections.length" class="mt-3 flex flex-wrap gap-2">
                <ElTag v-for="spec in item.specSelections" :key="`${item.orderItemId}-${spec.sortOrder}`" effect="plain">
                  {{ spec.groupName }}: {{ spec.itemName }}
                </ElTag>
              </div>
              <div v-if="item.remark" class="mt-2 text-sm text-g-500">备注：{{ item.remark }}</div>
            </div>
          </div>
        </ElCard>

        <ElRow :gutter="12">
          <ElCol :span="12">
            <ElCard shadow="never" class="h-full">
              <template #header>
                <div class="font-medium">支付记录</div>
              </template>
              <div class="space-y-3">
                <div
                  v-for="payment in order.paymentRecords"
                  :key="payment.paymentRecordId"
                  class="rounded-xl bg-[var(--el-fill-color-light)] p-3"
                >
                  <div class="flex items-center justify-between">
                    <span>{{ payment.paymentMethod }}</span>
                    <span>{{ formatCurrency(payment.amount) }}</span>
                  </div>
                  <div class="mt-1 text-xs text-g-500">
                    {{ getPaymentStatusText(payment.status) }} · {{ formatDateTime(payment.paidAt || payment.createdAt) }}
                  </div>
                </div>
                <ElEmpty v-if="!order.paymentRecords.length" description="暂无支付记录" :image-size="80" />
              </div>
            </ElCard>
          </ElCol>
          <ElCol :span="12">
            <ElCard shadow="never" class="h-full">
              <template #header>
                <div class="font-medium">退款记录</div>
              </template>
              <div class="space-y-3">
                <div
                  v-for="refund in order.refundRecords"
                  :key="refund.refundRecordId"
                  class="rounded-xl bg-[var(--el-fill-color-light)] p-3"
                >
                  <div class="flex items-center justify-between">
                    <span>{{ refund.refundNo }}</span>
                    <span>{{ formatCurrency(refund.refundAmount) }}</span>
                  </div>
                  <div class="mt-1 text-xs text-g-500">
                    {{ getRefundRecordStatusText(refund.status) }} · {{ formatDateTime(refund.requestedAt) }}
                  </div>
                  <div v-if="refund.reason" class="mt-1 text-xs text-g-500">{{ refund.reason }}</div>
                </div>
                <ElEmpty v-if="!order.refundRecords.length" description="暂无退款记录" :image-size="80" />
              </div>
            </ElCard>
          </ElCol>
        </ElRow>
      </div>
    </template>
  </ElDialog>
</template>

<script setup lang="ts">
  import {
    formatCurrency,
    formatDateTime,
    getFulfillmentTypeText,
    getOrderStatusText,
    getPaymentStatusText,
    getRefundRecordStatusText,
    getRefundStatusText
  } from './coffee-utils'

  const props = defineProps<{
    visible: boolean
    order?: Api.Coffee.OrderSummary | null
  }>()

  const emit = defineEmits<{
    (e: 'update:visible', value: boolean): void
  }>()

  const dialogVisible = computed({
    get: () => props.visible,
    set: (value: boolean) => emit('update:visible', value)
  })
</script>
