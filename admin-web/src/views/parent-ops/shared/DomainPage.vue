<template>
  <div class="domain-page art-full-height">
    <section class="rounded-3xl bg-[linear-gradient(135deg,#fff7e9_0%,#fff_42%,#f3fbff_100%)] p-6 shadow-sm dark:bg-[var(--default-box-color)]">
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p class="text-xs uppercase tracking-[0.24em] text-g-500">{{ config.domain }}</p>
          <h1 class="mt-2 text-3xl font-semibold text-g-900 dark:text-white">{{ config.title }}</h1>
          <p class="mt-2 max-w-3xl text-sm leading-6 text-g-600">{{ config.subtitle }}</p>
        </div>
        <ElSpace wrap alignment="center">
          <ElButton
            v-for="action in visibleHeaderActions"
            :key="action.key"
            :type="action.type || 'primary'"
            @click="handleHeaderAction(action)"
            v-ripple
          >
            {{ action.label }}
          </ElButton>
        </ElSpace>
      </div>
      <div class="mt-6">
        <DomainOverviewCards :metrics="config.summaryMetrics" :data="overviewData" />
      </div>
    </section>

    <ArtSearchBar
      v-model="searchForm"
      class="mt-4"
      :items="config.filters"
      :showExpand="config.filters.length > 4"
      @search="handleSearch"
      @reset="handleReset"
    />

    <ElCard class="art-table-card mt-4">
      <ArtTableHeader
        v-model:columns="columnChecks"
        :loading="loading"
        layout="refresh,size,fullscreen,columns,settings"
        @refresh="refreshAll"
      >
        <template #left>
          <ElSpace wrap>
            <ElTag type="info" effect="plain">真实接口分页</ElTag>
            <ElTag type="success" effect="plain">权限码控制</ElTag>
            <ElTag type="warning" effect="plain">运营闭环</ElTag>
          </ElSpace>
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

    <DomainDetailDrawer
      v-model:visible="detailVisible"
      :title="`${config.title}详情`"
      :detail="detailData"
      :fields="config.detailFields"
    />
  </div>
</template>

<script setup lang="ts">
  import { ElMessageBox, ElTag } from 'element-plus'
  import ArtButtonMore, {
    type ButtonMoreItem
  } from '@/components/core/forms/art-button-more/index.vue'
  import { useAuth } from '@/hooks/core/useAuth'
  import { useTable } from '@/hooks/core/useTable'
  import {
    fetchParentOpsDetail,
    fetchParentOpsList,
    fetchParentOpsOverview,
    submitParentOpsAction
  } from '@/api/parent-ops'
  import DomainOverviewCards from './DomainOverviewCards.vue'
  import DomainDetailDrawer from './DomainDetailDrawer.vue'
  import type { DomainPageConfig, DomainRowAction, DomainActionConfig } from './config'
  import { buildDateRangeParams, normalizeActionPayload } from './utils'

  defineOptions({ name: 'ParentOpsDomainPage' })

  const props = defineProps<{
    config: DomainPageConfig
  }>()

  const { hasAuth } = useAuth()

  const overviewData = ref<Api.ParentOps.DomainOverview | null>(null)
  const detailVisible = ref(false)
  const detailData = ref<Api.ParentOps.DomainDetail | null>(null)

  const searchForm = ref<Record<string, any>>({
    keyword: undefined,
    status: undefined,
    category: undefined,
    seasonId: undefined,
    classId: undefined,
    teacherId: undefined,
    studentId: undefined,
    parentId: undefined,
    dateRange: undefined,
    ...props.config.defaultParams
  })

  const normalizeParams = (form: Record<string, any>) => {
    const { dateRange, ...rest } = form
    return {
      ...rest,
      ...buildDateRangeParams(dateRange)
    }
  }

  const createColumns = () => {
    const list = [...props.config.columns]
    const rowActions = props.config.rowActions || []

    if (rowActions.length > 0) {
      list.push({
        prop: 'operation',
        label: '操作',
        width: 96,
        fixed: 'right',
        formatter: (row: Api.ParentOps.DomainListItem) =>
          h(ArtButtonMore, {
            list: rowActions.map((item) => toButtonItem(item)),
            onClick: (item: ButtonMoreItem) => handleRowAction(item.key as string, row)
          })
      })
    }

    return list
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
      apiFn: (params: Api.ParentOps.DomainSearchParams) =>
        fetchParentOpsList(props.config.domain, params),
      apiParams: {
        current: 1,
        size: 20,
        ...props.config.defaultParams
      },
      excludeParams: ['dateRange'],
      columnsFactory: createColumns
    }
  })

  const visibleHeaderActions = computed(() => {
    return (props.config.headerActions || []).filter((item) => !item.auth || hasAuth(item.auth))
  })

  const toButtonItem = (item: DomainRowAction): ButtonMoreItem => {
    return {
      key: item.action,
      label: item.label,
      auth: item.auth,
      icon: item.icon,
      color: item.color,
      disabled: item.disabled
    }
  }

  const loadOverview = async () => {
    try {
      overviewData.value = await fetchParentOpsOverview(
        props.config.domain,
        searchParams as Api.ParentOps.DomainSearchParams
      )
    } catch {
      overviewData.value = null
    }
  }

  const refreshAll = async () => {
    await refreshData()
    await loadOverview()
  }

  const handleSearch = async () => {
    Object.assign(searchParams, normalizeParams(searchForm.value))
    await getData()
    await loadOverview()
  }

  const handleReset = async () => {
    Object.assign(searchForm.value, {
      keyword: undefined,
      status: undefined,
      category: undefined,
      seasonId: undefined,
      classId: undefined,
      teacherId: undefined,
      studentId: undefined,
      parentId: undefined,
      dateRange: undefined,
      ...props.config.defaultParams
    })
    await resetSearchParams()
    await loadOverview()
  }

  const openDetail = async (id: string | number) => {
    detailVisible.value = true
    detailData.value = null
    try {
      detailData.value = await fetchParentOpsDetail(props.config.domain, id)
    } catch {
      detailVisible.value = false
    }
  }

  const executeAction = async (
    action: string,
    payload?: Api.ParentOps.DomainActionPayload,
    shouldRefresh = true
  ) => {
    await submitParentOpsAction(props.config.domain, action, payload)
    if (shouldRefresh) {
      await refreshAll()
    }
  }

  const handleHeaderAction = async (action: DomainActionConfig) => {
    try {
      if (action.confirm) {
        await ElMessageBox.confirm(
          action.confirmText || `确定执行“${action.label}”吗？`,
          '操作确认',
          {
            type: 'warning'
          }
        )
      }

      await executeAction(action.key, action.payload?.())
    } catch {
      return
    }
  }

  const handleRowAction = async (actionKey: string, row: Api.ParentOps.DomainListItem) => {
    if (actionKey === 'view') {
      await openDetail(row.id)
      return
    }

    const target = (props.config.rowActions || []).find((item) => item.action === actionKey)
    if (!target) return

    try {
      if (target.confirm) {
        await ElMessageBox.confirm(
          target.confirmText || `确定执行“${target.label}”吗？`,
          '操作确认',
          {
            type: 'warning'
          }
        )
      }

      await executeAction(actionKey, normalizeActionPayload(row, target.payload))
    } catch {
      return
    }
  }

  onMounted(async () => {
    await loadOverview()
  })

  defineExpose({
    openDetail,
    refreshAll
  })
</script>

<style scoped lang="scss">
  .domain-page {
    display: flex;
    flex-direction: column;
    gap: 0;
  }
</style>
