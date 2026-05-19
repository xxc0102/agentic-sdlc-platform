<template>
  <DomainPage :config="config" />
</template>

<script setup lang="ts">
  import DomainPage from '../shared/DomainPage.vue'
  import domainConfigs from '../shared/domainConfigs'

  defineOptions({ name: 'ParentOpsRuntimeStatus' })

  const config = domainConfigs['runtime-status']
</script>
