<template>
  <div class="art-full-height coffee-spec-page">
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
          <ElButton type="primary" v-auth="'create'" @click="openDialog()" v-ripple>新增规格组</ElButton>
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

    <ElDialog v-model="dialogVisible" :title="editingId ? '编辑规格组' : '新增规格组'" width="860px" align-center>
      <ElForm ref="formRef" :model="formData" :rules="rules" label-width="100px">
        <ElRow :gutter="12">
          <ElCol :span="12">
            <ElFormItem label="规格编码" prop="code">
              <ElInput v-model.trim="formData.code" maxlength="50" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="规格名称" prop="name">
              <ElInput v-model.trim="formData.name" maxlength="80" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="选择模式" prop="selectionMode">
              <ElRadioGroup v-model="formData.selectionMode">
                <ElRadio label="SINGLE" value="SINGLE">单选</ElRadio>
                <ElRadio label="MULTIPLE" value="MULTIPLE">多选</ElRadio>
              </ElRadioGroup>
            </ElFormItem>
          </ElCol>
          <ElCol :span="12">
            <ElFormItem label="排序" prop="sortOrder">
              <ElInputNumber v-model="formData.sortOrder" :min="0" :max="9999" class="w-full" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="24">
            <ElFormItem label="说明">
              <ElInput v-model.trim="formData.description" type="textarea" :rows="2" maxlength="255" />
            </ElFormItem>
          </ElCol>
          <ElCol :span="24">
            <ElFormItem label="状态">
              <ElSwitch v-model="formData.isEnabled" inline-prompt active-text="启用" inactive-text="停用" />
            </ElFormItem>
          </ElCol>
        </ElRow>
      </ElForm>

      <ElDivider content-position="left">规格项</ElDivider>

      <div class="space-y-3">
        <div
          v-for="(item, index) in formData.items"
          :key="item.localKey"
          class="rounded-2xl border border-[var(--el-border-color-light)] p-4"
        >
          <ElRow :gutter="12">
            <ElCol :span="6">
              <ElInput v-model.trim="item.code" maxlength="50" placeholder="编码" />
            </ElCol>
            <ElCol :span="6">
              <ElInput v-model.trim="item.name" maxlength="80" placeholder="名称" />
            </ElCol>
            <ElCol :span="4">
              <ElInput v-model.trim="item.priceDelta" placeholder="加价" />
            </ElCol>
            <ElCol :span="4">
              <ElInputNumber v-model="item.sortOrder" :min="0" :max="9999" class="w-full" />
            </ElCol>
            <ElCol :span="4" class="flex items-center justify-end gap-2">
              <ElCheckbox v-model="item.isDefault">默认</ElCheckbox>
              <ElSwitch v-model="item.isEnabled" />
              <ElButton text type="danger" @click="removeItem(index)">删除</ElButton>
            </ElCol>
          </ElRow>
        </div>
        <ElButton @click="addItem" v-ripple>新增规格项</ElButton>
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
  import {
    fetchAdminCoffeeDetail,
    fetchAdminCoffeeList,
    submitAdminCoffeeAction
  } from '@/api/coffee-admin'
  import { getSpecSelectionModeText } from '../shared/coffee-utils'

  defineOptions({ name: 'CoffeeSpecGroups' })

  interface SpecGroupRow {
    id: string
    specCode: string
    specName: string
    selectionMode: Api.Coffee.SpecSelectionMode
    itemCount: number
    status: 'ENABLED' | 'DISABLED'
    sortOrder: number
    updatedAt: string
  }

  interface EditableSpecItem {
    localKey: string
    itemId?: string
    code: string
    name: string
    priceDelta: string
    isDefault: boolean
    isEnabled: boolean
    sortOrder: number
  }

  const domain = 'coffee-spec-groups'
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
    selectionMode: 'SINGLE' as Api.Coffee.SpecSelectionMode,
    description: '',
    isEnabled: true,
    sortOrder: 0,
    items: [] as EditableSpecItem[]
  })

  const rules: FormRules = {
    code: [{ required: true, message: '请输入规格编码', trigger: 'blur' }],
    name: [{ required: true, message: '请输入规格名称', trigger: 'blur' }],
    selectionMode: [{ required: true, message: '请选择选择模式', trigger: 'change' }]
  }

  const searchItems = computed(() => [
    {
      label: '关键词',
      key: 'keyword',
      type: 'input',
      props: {
        clearable: true,
        placeholder: '搜索规格编码/名称'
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
        fetchAdminCoffeeList<SpecGroupRow>(domain, {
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
        { prop: 'specCode', label: '规格编码', minWidth: 180 },
        { prop: 'specName', label: '规格名称', minWidth: 180 },
        {
          prop: 'selectionMode',
          label: '选择模式',
          width: 100,
          formatter: (row: SpecGroupRow) => getSpecSelectionModeText(row.selectionMode)
        },
        { prop: 'itemCount', label: '规格项数', width: 100 },
        { prop: 'sortOrder', label: '排序', width: 90 },
        {
          prop: 'status',
          label: '状态',
          width: 100,
          formatter: (row: SpecGroupRow) =>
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
          formatter: (row: SpecGroupRow) =>
            h('div', [
              h(ArtButtonTable, { type: 'edit', onClick: () => openDialog(row.id) }),
              h(ArtButtonTable, { type: 'delete', onClick: () => handleDelete(row) })
            ])
        }
      ]
    }
  })

  const createSpecItem = (): EditableSpecItem => ({
    localKey: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    code: '',
    name: '',
    priceDelta: '0.00',
    isDefault: false,
    isEnabled: true,
    sortOrder: 0
  })

  const addItem = () => {
    formData.items.push(createSpecItem())
  }

  const removeItem = (index: number) => {
    formData.items.splice(index, 1)
  }

  const resetForm = () => {
    editingId.value = ''
    Object.assign(formData, {
      code: '',
      name: '',
      selectionMode: 'SINGLE',
      description: '',
      isEnabled: true,
      sortOrder: 0
    })
    formData.items.splice(0, formData.items.length, createSpecItem())
  }

  const openDialog = async (id?: string) => {
    resetForm()
    if (id) {
      editingId.value = id
      const detail = (await fetchAdminCoffeeDetail(domain, id)) as Api.Coffee.SpecGroupSummary & {
        id: string
      }
      Object.assign(formData, {
        code: detail.code,
        name: detail.name,
        selectionMode: detail.selectionMode,
        description: detail.description || '',
        isEnabled: detail.isEnabled,
        sortOrder: detail.sortOrder
      })
      formData.items.splice(
        0,
        formData.items.length,
        ...detail.items.map((item: Api.Coffee.SpecItemSummary) => ({
          localKey: `${item.itemId}-${Math.random().toString(36).slice(2, 8)}`,
          itemId: item.itemId,
          code: item.code,
          name: item.name,
          priceDelta: item.priceDelta,
          isDefault: item.isDefault,
          isEnabled: item.isEnabled,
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
      current: 1
    })
    await getData()
  }

  const handleReset = async () => {
    searchForm.value.keyword = undefined
    searchForm.value.status = undefined
    await resetSearchParams()
  }

  const handleSubmit = async () => {
    if (!formRef.value) return
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return
    if (!formData.items.length || formData.items.some((item) => !item.code.trim() || !item.name.trim())) {
      ElMessage.warning('请完整填写至少一个规格项')
      return
    }

    submitLoading.value = true
    try {
      await submitAdminCoffeeAction(domain, editingId.value ? 'edit' : 'create', {
        id: editingId.value || undefined,
        code: formData.code,
        name: formData.name,
        selectionMode: formData.selectionMode,
        description: formData.description,
        sortOrder: formData.sortOrder,
        status: formData.isEnabled ? 'ENABLED' : 'DISABLED',
        items: formData.items.map(({ localKey: _localKey, ...rest }) => rest)
      })
      dialogVisible.value = false
      await refreshData()
    } finally {
      submitLoading.value = false
    }
  }

  const handleDelete = async (row: SpecGroupRow) => {
    await ElMessageBox.confirm(`确认删除规格组「${row.specName}」吗？`, '删除规格组', {
      type: 'warning'
    })
    await submitAdminCoffeeAction(domain, 'delete', { id: row.id })
    await refreshData()
  }
</script>
