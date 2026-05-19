<template>
  <ElDrawer
    v-model="visibleModel"
    :title="title"
    :size="560"
    destroy-on-close
    append-to-body
    class="domain-detail-drawer"
  >
    <div class="space-y-4">
      <div
        v-for="field in fields"
        :key="field.key"
        class="rounded-xl border border-[var(--el-border-color-light)] bg-[var(--default-box-color)] p-4"
      >
        <p class="text-xs uppercase tracking-[0.12em] text-g-500">{{ field.label }}</p>
        <p class="mt-2 break-all text-sm leading-6 text-g-800 dark:text-g-100">
          {{ formatValue(detail?.[field.key]) }}
        </p>
      </div>
    </div>
  </ElDrawer>
</template>

<script setup lang="ts">
  defineOptions({ name: 'DomainDetailDrawer' })

  const visibleModel = defineModel<boolean>('visible', { default: false })

  defineProps<{
    title: string
    detail?: Api.ParentOps.DomainDetail | null
    fields: Array<{ key: string; label: string }>
  }>()

  const formatValue = (value: unknown) => {
    if (value == null || value === '') return '--'
    if (Array.isArray(value)) return value.join('、')
    if (typeof value === 'object') return JSON.stringify(value, null, 2)
    return String(value)
  }
</script>
