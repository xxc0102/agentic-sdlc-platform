<template>
  <div class="grid grid-cols-4 gap-3 max-2xl:grid-cols-2 max-sm:grid-cols-1">
    <article
      v-for="metric in metrics"
      :key="metric.key"
      class="rounded-2xl border border-[var(--el-border-color-light)] bg-[var(--default-box-color)] p-4"
    >
      <div class="flex items-center justify-between">
        <span class="text-sm text-g-500">{{ metric.label }}</span>
        <span
          class="rounded-full px-2.5 py-1 text-xs font-medium"
          :class="toneClassMap[metric.tone || 'primary']"
        >
          {{ metric.key }}
        </span>
      </div>
      <p class="mt-4 text-3xl font-semibold text-g-900 dark:text-white">
        {{ formatMetricValue(data?.[metric.key], metric.suffix) }}
      </p>
    </article>
  </div>
</template>

<script setup lang="ts">
  import type { SummaryMetric } from './config'
  import { toneClassMap, formatMetricValue } from './utils'

  defineOptions({ name: 'DomainOverviewCards' })

  defineProps<{
    metrics: SummaryMetric[]
    data?: Api.ParentOps.DomainOverview | null
  }>()
</script>
