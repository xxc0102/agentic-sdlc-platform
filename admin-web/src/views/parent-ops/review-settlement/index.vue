<template>
  <DomainPage :config="config" />
</template>

<script setup lang="ts">
  import DomainPage from '../shared/DomainPage.vue'
  import domainConfigs from '../shared/domainConfigs'

  defineOptions({ name: 'ParentOpsReviewSettlement' })

  const config = domainConfigs['review-settlement']
</script>
