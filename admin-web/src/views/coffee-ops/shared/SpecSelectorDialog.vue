<template>
  <ElDialog v-model="dialogVisible" width="720px" align-center :title="`选择规格 - ${product?.name || ''}`">
    <template v-if="product">
      <div class="space-y-4">
        <ElCard
          v-for="binding in product.specBindings"
          :key="binding.bindingId"
          shadow="never"
          class="border border-[var(--el-border-color-light)]"
        >
          <div class="mb-3 flex items-center justify-between">
            <div class="font-medium text-g-900">
              {{ binding.specGroup.name }}
              <ElTag v-if="binding.isRequired" size="small" type="danger" effect="plain">必选</ElTag>
            </div>
            <div class="text-xs text-g-500">
              {{ binding.specGroup.selectionMode === 'MULTIPLE' ? `最多 ${binding.maxSelections} 项` : '单选' }}
            </div>
          </div>

          <ElCheckboxGroup
            v-if="binding.specGroup.selectionMode === 'MULTIPLE'"
            v-model="selectedByGroup[binding.specGroupId]"
            :max="binding.maxSelections"
          >
            <ElSpace wrap>
              <ElCheckbox
                v-for="item in binding.specGroup.items"
                :key="item.itemId"
                :label="item.itemId"
              >
                {{ item.name }}
                <span class="text-g-500">{{ formatPriceDelta(item.priceDelta) }}</span>
              </ElCheckbox>
            </ElSpace>
          </ElCheckboxGroup>

          <ElRadioGroup v-else v-model="singleSelectedByGroup[binding.specGroupId]">
            <ElSpace wrap>
              <ElRadio
                v-for="item in binding.specGroup.items"
                :key="item.itemId"
                :label="item.itemId"
              >
                {{ item.name }}
                <span class="text-g-500">{{ formatPriceDelta(item.priceDelta) }}</span>
              </ElRadio>
            </ElSpace>
          </ElRadioGroup>
        </ElCard>

        <ElInput
          v-model.trim="remark"
          maxlength="255"
          show-word-limit
          type="textarea"
          :rows="3"
          placeholder="备注，如少冰、先做"
        />
      </div>
    </template>

    <template #footer>
      <ElButton @click="dialogVisible = false">取消</ElButton>
      <ElButton type="primary" @click="handleConfirm">加入购物车</ElButton>
    </template>
  </ElDialog>
</template>

<script setup lang="ts">
  import type { CartSelection } from './types'

  const props = defineProps<{
    visible: boolean
    product?: Api.Coffee.ProductSummary | null
  }>()

  const emit = defineEmits<{
    (e: 'update:visible', value: boolean): void
    (
      e: 'confirm',
      payload: {
        product: Api.Coffee.ProductSummary
        specItemIds: string[]
        selections: CartSelection[]
        remark?: string
      }
    ): void
  }>()

  const dialogVisible = computed({
    get: () => props.visible,
    set: (value: boolean) => emit('update:visible', value)
  })

  const selectedByGroup = reactive<Record<string, string[]>>({})
  const singleSelectedByGroup = reactive<Record<string, string>>({})
  const remark = ref('')

  const resetSelections = () => {
    Object.keys(selectedByGroup).forEach((key) => delete selectedByGroup[key])
    Object.keys(singleSelectedByGroup).forEach((key) => delete singleSelectedByGroup[key])
    remark.value = ''

    props.product?.specBindings.forEach((binding: Api.Coffee.ProductSpecBindingSummary) => {
      if (binding.specGroup.selectionMode === 'MULTIPLE') {
        selectedByGroup[binding.specGroupId] = binding.specGroup.items
          .filter((item: Api.Coffee.SpecItemSummary) => item.isDefault)
          .map((item: Api.Coffee.SpecItemSummary) => item.itemId)
      } else {
        const defaultItem = binding.specGroup.items.find(
          (item: Api.Coffee.SpecItemSummary) => item.isDefault
        )
        singleSelectedByGroup[binding.specGroupId] = defaultItem?.itemId || ''
      }
    })
  }

  const formatPriceDelta = (priceDelta: string) => {
    const amount = Number(priceDelta || 0)
    if (amount === 0) return ''
    return amount > 0 ? `+¥${amount.toFixed(2)}` : `-¥${Math.abs(amount).toFixed(2)}`
  }

  watch(
    () => [props.visible, props.product?.productId],
    ([visible]) => {
      if (visible) {
        resetSelections()
      }
    },
    { immediate: true }
  )

  const handleConfirm = () => {
    if (!props.product) return

    const selections: CartSelection[] = []
    const specItemIds: string[] = []

    for (const binding of props.product.specBindings) {
      const chosenIds =
        binding.specGroup.selectionMode === 'MULTIPLE'
          ? selectedByGroup[binding.specGroupId] || []
          : singleSelectedByGroup[binding.specGroupId]
            ? [singleSelectedByGroup[binding.specGroupId]]
            : []

      if (binding.isRequired && chosenIds.length < binding.minSelections) {
        ElMessage.warning(`${binding.specGroup.name} 至少选择 ${binding.minSelections} 项`)
        return
      }

      if (chosenIds.length > binding.maxSelections) {
        ElMessage.warning(`${binding.specGroup.name} 最多选择 ${binding.maxSelections} 项`)
        return
      }

      chosenIds.forEach((itemId) => {
        const item = binding.specGroup.items.find(
          (candidate: Api.Coffee.SpecItemSummary) => candidate.itemId === itemId
        )
        if (!item) return

        specItemIds.push(itemId)
        selections.push({
          specGroupId: binding.specGroupId,
          specGroupName: binding.specGroup.name,
          itemId,
          itemName: item.name,
          priceDelta: item.priceDelta
        })
      })
    }

    emit('confirm', {
      product: props.product,
      specItemIds,
      selections,
      remark: remark.value || undefined
    })
    dialogVisible.value = false
  }
</script>
