<template>
  <div class="art-full-height coffee-products-page">
    <ArtSearchBar
      v-model="searchForm"
      :items="searchItems"
      :showExpand="false"
      @search="handleSearch"
      @reset="handleReset"
    />

    <ElCard class="art-table-card mt-4">
      <ArtTableHeader v-model:columns="columnChecks" :loading="loading" @refresh="refreshData">
        <template #left>
          <ElButton type="primary" v-auth="'create'" @click="openDialog()" v-ripple>新增商品</ElButton>
        </template>
      </ArtTableHeader>

      <ArtTable
        :loading="loading"
        :data="data"
        :columns="columns"
        :pagination="pagination"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <ElDialog v-model="dialogVisible" :title="editingId ? '编辑商品' : '新增商品'" width="980px" align-center>
      <ElForm ref="formRef" :model="formData" :rules="rules" label-width="110px">
        <ElRow :gutter="12">
          <ElCol :span="12">
            <ElFormItem label="商品分类" prop="categoryId">
              <ElSelect v-model="formData.categoryId" placeholder="请选择分类">
                <ElOption
                  v-for="item in categoryOptions"
                  :key="item.categoryId"
                  :label="item.name"
                  :value="item.categoryId"
                />
              </ElSelect>
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="商品编码" prop="code">
              <ElInput v-model.trim="formData.code" maxlength="50" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="商品名称" prop="name">
              <ElInput v-model.trim="formData.name" maxlength="120" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="基础价格" prop="basePrice">
              <ElInput v-model.trim="formData.basePrice" placeholder="如 18.00" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="库存" prop="stockQuantity">
              <ElInputNumber v-model="formData.stockQuantity" :min="0" :max="999999" class="w-full" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="排序" prop="sortOrder">
              <ElInputNumber v-model="formData.sortOrder" :min="0" :max="999999" class="w-full" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="商品状态" prop="status">
              <ElSelect v-model="formData.status">
                <ElOption label="上架中" value="ACTIVE" />
                <ElOption label="已下架" value="OFF_SHELF" />
                <ElOption label="已售罄" value="SOLD_OUT" />
              </ElSelect>
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="图片资产 ID">
              <ElInput v-model.trim="formData.imageAssetId" placeholder="可选，填写上传后的 assetId" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="24">
            <ElFormItem label="商品描述">
              <ElInput v-model.trim="formData.description" type="textarea" :rows="3" maxlength="255" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="推荐商品">
              <ElSwitch v-model="formData.isRecommend" inline-prompt active-text="推荐" inactive-text="普通" />
            </ElFormItem>
          </ElCol>
        </ElRow>
      </ElForm>

      <ElDivider content-position="left">规格绑定</ElDivider>
      <div class="space-y-3">
        <div
          v-for="binding in formData.specBindings"
          :key="binding.specGroupId"
          class="rounded-2xl border border-[var(--el-border-color-light)] p-4"
        >
          <ElRow :gutter="12">
            <ElCol :span="8">
              <ElSelect v-model="binding.specGroupId" placeholder="选择规格组">
                <ElOption
                  v-for="item in specGroupOptions"
                  :key="item.specGroupId"
                  :label="item.name"
                  :value="item.specGroupId"
                />
              </ElSelect>
            </ElCol>
            <ElCol :span="4">
              <ElSwitch v-model="binding.isRequired" inline-prompt active-text="必选" inactive-text="可选" />
            </ElCol>
            <ElCol :span="4">
              <ElInputNumber v-model="binding.minSelections" :min="0" :max="99" class="w-full" />
            </ElCol>
            <ElCol :span="4">
              <ElInputNumber v-model="binding.maxSelections" :min="1" :max="99" class="w-full" />
            </ElCol>
            <ElCol :span="3">
              <ElInputNumber v-model="binding.sortOrder" :min="0" :max="9999" class="w-full" />
            </ElCol>
            <ElCol :span="1" class="text-right">
              <ElButton text type="danger" @click="removeBinding(binding.specGroupId)">删除</ElButton>
            </ElCol>
          </ElRow>
        </div>
        <ElButton @click="addBinding" v-ripple>新增规格绑定</ElButton>
      </div>

      <template #footer>
        <ElButton @click="dialogVisible = false">取消</ElButton>
        <ElButton type="primary" :loading="submitLoading" @click="handleSubmit">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import type { FormInstance, FormRules } from 'element-plus'
  import { ElMessageBox, ElTag } from 'element-plus'
  import ArtButtonTable from '@/components/core/forms/art-button-table/index.vue'
  import { useTable } from '@/hooks/core/useTable'
  import type { CoffeeCategorySummary, CoffeeSpecGroupSummary } from '../../../../../shared-contracts/src/contracts'
  import {
    fetchAdminCoffeeDetail,
    fetchAdminCoffeeList,
    submitAdminCoffeeAction
  } from '@/api/coffee-admin'
  import { fetchCoffeeCategories, fetchCoffeeSpecGroups } from '@/api/coffee'
  import {
    formatCurrency,
    getProductStatusTag,
    getProductStatusText
  } from '../shared/coffee-utils'

  defineOptions({ name: 'CoffeeProducts' })

  interface ProductRow {
    id: string
    productCode: string
    productName: string
    categoryName: string
    status: Api.Coffee.ProductStatus
    basePrice: string
    stockQuantity: number
    soldCount: number
    sortOrder: number
    isRecommend: boolean
    updatedAt: string
  }

  interface BindingFormItem {
    specGroupId: string
    isRequired: boolean
    minSelections: number
    maxSelections: number
    sortOrder: number
  }

  const domain = 'coffee-products'
  const searchForm = ref({
    keyword: undefined,
    status: undefined,
    categoryId: undefined
  })
  const dialogVisible = ref(false)
  const submitLoading = ref(false)
  const editingId = ref('')
  const formRef = ref<FormInstance>()
  const categoryOptions = ref<Api.Coffee.CategorySummary[]>([])
  const specGroupOptions = ref<Api.Coffee.SpecGroupSummary[]>([])
  const formData = reactive({
    categoryId: '',
    code: '',
    name: '',
    description: '',
    status: 'ACTIVE' as Api.Coffee.ProductStatus,
    basePrice: '0.00',
    stockQuantity: 0,
    sortOrder: 0,
    imageAssetId: '',
    isRecommend: false,
    specBindings: [] as BindingFormItem[]
  })

  const rules: FormRules = {
    categoryId: [{ required: true, message: '请选择商品分类', trigger: 'change' }],
    code: [{ required: true, message: '请输入商品编码', trigger: 'blur' }],
    name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
    basePrice: [{ required: true, message: '请输入基础价格', trigger: 'blur' }]
  }

  const searchItems = computed(() => [
    {
      label: '关键词',
      key: 'keyword',
      type: 'input',
      props: {
        clearable: true,
        placeholder: '搜索商品编码/名称'
      }
    },
    {
      label: '分类',
      key: 'categoryId',
      type: 'select',
      props: {
        clearable: true,
        placeholder: '全部分类',
        options: categoryOptions.value.map((item: Api.Coffee.CategorySummary) => ({
          label: item.name,
          value: item.categoryId
        }))
      }
    },
    {
      label: '状态',
      key: 'status',
      type: 'select',
      props: {
        clearable: true,
        placeholder: '全部状态',
        options: [
          { label: '上架中', value: 'ACTIVE' },
          { label: '已下架', value: 'OFF_SHELF' },
          { label: '已售罄', value: 'SOLD_OUT' }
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
        fetchAdminCoffeeList<ProductRow>(domain, {
          current: Number(params.current) || 1,
          size: Number(params.size) || 20,
          keyword: String(params.keyword ?? ''),
          status: String(params.status ?? ''),
          category: String(params.categoryId ?? '')
        }),
      apiParams: {
        current: 1,
        size: 20,
        keyword: '',
        status: '',
        categoryId: ''
      },
      columnsFactory: () => [
        { type: 'index', label: '序号', width: 70 },
        { prop: 'productCode', label: '商品编码', minWidth: 150 },
        { prop: 'productName', label: '商品名称', minWidth: 180 },
        { prop: 'categoryName', label: '所属分类', minWidth: 120 },
        {
          prop: 'basePrice',
          label: '基础价格',
          width: 110,
          formatter: (row: ProductRow) => formatCurrency(row.basePrice)
        },
        { prop: 'stockQuantity', label: '库存', width: 90 },
        { prop: 'soldCount', label: '销量', width: 90 },
        {
          prop: 'status',
          label: '状态',
          width: 110,
          formatter: (row: ProductRow) =>
            h(ElTag, { type: getProductStatusTag(row.status) }, () => getProductStatusText(row.status))
        },
        {
          prop: 'isRecommend',
          label: '推荐',
          width: 90,
          formatter: (row: ProductRow) =>
            h(ElTag, { type: row.isRecommend ? 'warning' : 'info' }, () =>
              row.isRecommend ? '推荐' : '普通'
            )
        },
        { prop: 'updatedAt', label: '更新时间', minWidth: 180 },
        {
          prop: 'operation',
          label: '操作',
          width: 150,
          fixed: 'right',
          formatter: (row: ProductRow) =>
            h('div', [
              h(ArtButtonTable, { type: 'edit', onClick: () => openDialog(row.id) }),
              h(ArtButtonTable, {
                type: 'view',
                onClick: () => toggleStatus(row),
                icon: row.status === 'ACTIVE' ? 'ri:pause-circle-line' : 'ri:play-circle-line'
              }),
              h(ArtButtonTable, { type: 'delete', onClick: () => handleDelete(row) })
            ])
        }
      ]
    }
  })

  const loadOptions = async () => {
    const [categories, specGroups] = await Promise.all([
      fetchCoffeeCategories({ page: 1, pageSize: 200, sortBy: 'sortOrder', sortDir: 'ASC' }),
      fetchCoffeeSpecGroups({ page: 1, pageSize: 200, sortBy: 'sortOrder', sortDir: 'ASC' })
    ])
    categoryOptions.value = categories.items.filter((item: CoffeeCategorySummary) => item.isEnabled)
    specGroupOptions.value = specGroups.items.filter((item: CoffeeSpecGroupSummary) => item.isEnabled)
  }

  const addBinding = () => {
    formData.specBindings.push({
      specGroupId: '',
      isRequired: false,
      minSelections: 0,
      maxSelections: 1,
      sortOrder: formData.specBindings.length
    })
  }

  const removeBinding = (specGroupId: string) => {
    const next = formData.specBindings.filter((item) => item.specGroupId !== specGroupId)
    formData.specBindings.splice(0, formData.specBindings.length, ...next)
  }

  const resetForm = () => {
    editingId.value = ''
    Object.assign(formData, {
      categoryId: '',
      code: '',
      name: '',
      description: '',
      status: 'ACTIVE',
      basePrice: '0.00',
      stockQuantity: 0,
      sortOrder: 0,
      imageAssetId: '',
      isRecommend: false
    })
    formData.specBindings.splice(0, formData.specBindings.length)
  }

  const openDialog = async (id?: string) => {
    resetForm()
    if (id) {
      editingId.value = id
      const detail = (await fetchAdminCoffeeDetail(domain, id)) as Api.Coffee.ProductSummary & {
        id: string
      }
      Object.assign(formData, {
        categoryId: detail.categoryId,
        code: detail.code,
        name: detail.name,
        description: detail.description || '',
        status: detail.status,
        basePrice: detail.basePrice,
        stockQuantity: detail.stockQuantity,
        sortOrder: detail.sortOrder,
        imageAssetId: detail.imageAssetId || '',
        isRecommend: detail.isRecommend
      })
      formData.specBindings.splice(
        0,
        formData.specBindings.length,
        ...detail.specBindings.map((item: Api.Coffee.ProductSpecBindingSummary) => ({
          specGroupId: item.specGroupId,
          isRequired: item.isRequired,
          minSelections: item.minSelections,
          maxSelections: item.maxSelections,
          sortOrder: item.sortOrder
        }))
      )
    }
    dialogVisible.value = true
    nextTick(() => formRef.value?.clearValidate())
  }

  const handleSearch = async () => {
    Object.assign(searchParams, {
      keyword: searchForm.value.keyword || '',
      status: searchForm.value.status || '',
      categoryId: searchForm.value.categoryId || '',
      current: 1
    })
    await getData()
  }

  const handleReset = async () => {
    searchForm.value.keyword = undefined
    searchForm.value.status = undefined
    searchForm.value.categoryId = undefined
    await resetSearchParams()
  }

  const handleSubmit = async () => {
    if (!formRef.value) return
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return

    const duplicateSpecGroup = new Set<string>()
    if (formData.specBindings.some((item) => !item.specGroupId || duplicateSpecGroup.has(item.specGroupId))) {
      ElMessage.warning('规格绑定不能为空且不能重复')
      return
    }
    formData.specBindings.forEach((item) => duplicateSpecGroup.add(item.specGroupId))

    submitLoading.value = true
    try {
      await submitAdminCoffeeAction(domain, editingId.value ? 'edit' : 'create', {
        id: editingId.value || undefined,
        categoryId: formData.categoryId,
        code: formData.code,
        name: formData.name,
        description: formData.description,
        status: formData.status,
        basePrice: formData.basePrice,
        stockQuantity: formData.stockQuantity,
        sortOrder: formData.sortOrder,
        imageAssetId: formData.imageAssetId || undefined,
        isRecommend: formData.isRecommend,
        specBindings: formData.specBindings
      })
      dialogVisible.value = false
      await refreshData()
    } finally {
      submitLoading.value = false
    }
  }

  const handleDelete = async (row: ProductRow) => {
    await ElMessageBox.confirm(`确认删除商品「${row.productName}」吗？`, '删除商品', {
      type: 'warning'
    })
    await submitAdminCoffeeAction(domain, 'delete', { id: row.id })
    await refreshData()
  }

  const toggleStatus = async (row: ProductRow) => {
    const nextStatus = row.status === 'ACTIVE' ? 'OFF_SHELF' : 'ACTIVE'
    const detail = (await fetchAdminCoffeeDetail(domain, row.id)) as Api.Coffee.ProductSummary & {
      id: string
    }
    await submitAdminCoffeeAction(domain, 'publish', {
      id: row.id,
      categoryId: detail.categoryId,
      imageAssetId: detail.imageAssetId || undefined,
      code: detail.code,
      name: detail.name,
      description: detail.description,
      basePrice: detail.basePrice,
      stockQuantity: detail.stockQuantity,
      sortOrder: detail.sortOrder,
      isRecommend: detail.isRecommend,
      specBindings: detail.specBindings.map((item: Api.Coffee.ProductSpecBindingSummary) => ({
        specGroupId: item.specGroupId,
        isRequired: item.isRequired,
        minSelections: item.minSelections,
        maxSelections: item.maxSelections,
        sortOrder: item.sortOrder
      })),
      status: nextStatus
    })
    await refreshData()
  }

  onMounted(async () => {
    await loadOptions()
  })
</script>
