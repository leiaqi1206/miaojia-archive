<script setup lang="ts">
import CareItemPanel from './CareItemPanel.vue'

defineProps<{ catId: string }>()
</script>

<template>
  <CareItemPanel :cat-id="catId" kind="vaccine" />
</template>
