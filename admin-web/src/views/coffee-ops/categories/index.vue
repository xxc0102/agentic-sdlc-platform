<template>
  <div class="art-full-height coffee-categories-page">
    <section class="rounded-3xl bg-[linear-gradient(135deg,#fff8ed_0%,#ffffff_48%,#eef6ff_100%)] p-6 shadow-sm">
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p class="text-xs uppercase tracking-[0.24em] text-g-500">Store Operations</p>
          <h1 class="mt-2 text-3xl font-semibold text-g-900">分类管理</h1>
          <p class="mt-2 text-sm leading-6 text-g-600">
            管理收银台展示分类、启停状态和排序，所有操作直接写入真实后端。
          </p>
        </div>
        <ElSpace wrap>
          <ElTag effect="plain" type="success">启用分类 {{ overview.enabledCategories ?? 0 }}</ElTag>
          <ElTag effect="plain" type="info">总分类 {{ overview.totalCategories ?? 0 }}</ElTag>
        </ElSpace>
      </div>
    </section>

    <ArtSearchBar
      v-model="searchForm"
      class="mt-4"
      :items="searchItems"
      :showExpand="false"
      @search="handleSearch"
      @reset="handleReset"
    />

    <ElCard class="art-table-card mt-4">
      <ArtTableHeader v-model:columns="columnChecks" :loading="loading" @refresh="refreshAll">
        <template #left>
          <ElButton type="primary" v-auth="'create'" @click="openDialog()" v-ripple>新增分类</ElButton>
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

    <ElDialog v-model="dialogVisible" :title="editingId ? '编辑分类' : '新增分类'" width="520px" align-center>
      <ElForm ref="formRef" :model="formData" :rules="rules" label-width="96px">
        <ElFormItem label="分类编码" prop="code">
          <ElInput v-model.trim="formData.code" maxlength="50" placeholder="如 CLASSIC_COFFEE" />
        </ElFormItem>
        <ElFormItem label="分类名称" prop="name">
          <ElInput v-model.trim="formData.name" maxlength="80" placeholder="请输入分类名称" />
        </ElFormItem>
        <ElFormItem label="排序" prop="sortOrder">
          <ElInputNumber v-model="formData.sortOrder" :min="0" :max="9999" class="w-full" />
        </ElFormItem>
        <ElFormItem label="状态" prop="isEnabled">
          <ElSwitch v-model="formData.isEnabled" inline-prompt active-text="启用" inactive-text="停用" />
        </ElFormItem>
      </ElForm>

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
  import { fetchAdminCoffeeOverview, fetchAdminCoffeeList, submitAdminCoffeeAction } from '@/api/coffee-admin'

  defineOptions({ name: 'CoffeeCategories' })

  interface CategoryRow {
    id: string
    categoryCode: string
    categoryName: string
    sortOrder: number
    productCount: number
    status: 'ENABLED' | 'DISABLED'
    updatedAt: string
  }

  const domain = 'coffee-categories'
  const overview = ref<Record<string, unknown>>({})
  const searchForm = ref({
    keyword: undefined,
    status: undefined
  })
  const dialogVisible = ref(false)
  const submitLoading = ref(false)
  const editingId = ref('')
  const formRef = ref<FormInstance>()
  const formData = reactive({
    code: '',
    name: '',
    sortOrder: 0,
    isEnabled: true
  })

  const rules: FormRules = {
    code: [{ required: true, message: '请输入分类编码', trigger: 'blur' }],
    name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }]
  }

  const searchItems = computed(() => [
    {
      label: '关键词',
      key: 'keyword',
      type: 'input',
      props: {
        clearable: true,
        placeholder: '搜索分类编码/名称'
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
          { label: '启用', value: 'ENABLED' },
          { label: '停用', value: 'DISABLED' }
        ]
      }
    }
  ])

  const loadOverview = async () => {
    overview.value = await fetchAdminCoffeeOverview(domain)
  }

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
        fetchAdminCoffeeList<CategoryRow>(domain, {
          current: Number(params.current) || 1,
          size: Number(params.size) || 20,
          keyword: String(params.keyword ?? ''),
          status: String(params.status ?? '')
        }),
      apiParams: {
        current: 1,
        size: 20,
        keyword: '',
        status: ''
      },
      columnsFactory: () => [
        { type: 'index', label: '序号', width: 70 },
        { prop: 'categoryCode', label: '分类编码', minWidth: 180 },
        { prop: 'categoryName', label: '分类名称', minWidth: 160 },
        { prop: 'sortOrder', label: '排序', width: 90 },
        { prop: 'productCount', label: '商品数', width: 90 },
        {
          prop: 'status',
          label: '状态',
          width: 100,
          formatter: (row: CategoryRow) =>
            h(ElTag, { type: row.status === 'ENABLED' ? 'success' : 'info' }, () =>
              row.status === 'ENABLED' ? '启用' : '停用'
            )
        },
        { prop: 'updatedAt', label: '更新时间', minWidth: 180 },
        {
          prop: 'operation',
          label: '操作',
          width: 120,
          fixed: 'right',
          formatter: (row: CategoryRow) =>
            h('div', [
              h(ArtButtonTable, { type: 'edit', onClick: () => openDialog(row) }),
              h(ArtButtonTable, { type: 'delete', onClick: () => handleDelete(row) })
            ])
        }
      ]
    }
  })

  const resetForm = () => {
    editingId.value = ''
    Object.assign(formData, {
      code: '',
      name: '',
      sortOrder: 0,
      isEnabled: true
    })
  }

  const openDialog = (row?: CategoryRow) => {
    resetForm()
    if (row) {
      editingId.value = row.id
      Object.assign(formData, {
        code: row.categoryCode,
        name: row.categoryName,
        sortOrder: row.sortOrder,
        isEnabled: row.status === 'ENABLED'
      })
    }
    dialogVisible.value = true
    nextTick(() => formRef.value?.clearValidate())
  }

  const refreshAll = async () => {
    await refreshData()
    await loadOverview()
  }

  const handleSearch = async () => {
    Object.assign(searchParams, {
      keyword: searchForm.value.keyword || '',
      status: searchForm.value.status || '',
      current: 1
    })
    await getData()
    await loadOverview()
  }

  const handleReset = async () => {
    searchForm.value.keyword = undefined
    searchForm.value.status = undefined
    await resetSearchParams()
    await loadOverview()
  }

  const handleSubmit = async () => {
    if (!formRef.value) return
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return

    submitLoading.value = true
    try {
      await submitAdminCoffeeAction(domain, editingId.value ? 'edit' : 'create', {
        id: editingId.value || undefined,
        code: formData.code,
        name: formData.name,
        sortOrder: formData.sortOrder,
        status: formData.isEnabled ? 'ENABLED' : 'DISABLED'
      })
      dialogVisible.value = false
      await refreshAll()
    } finally {
      submitLoading.value = false
    }
  }

  const handleDelete = async (row: CategoryRow) => {
    await ElMessageBox.confirm(`确认删除分类「${row.categoryName}」吗？`, '删除分类', {
      type: 'warning'
    })
    await submitAdminCoffeeAction(domain, 'delete', { id: row.id })
    await refreshAll()
  }

  onMounted(async () => {
    await loadOverview()
  })
</script>
