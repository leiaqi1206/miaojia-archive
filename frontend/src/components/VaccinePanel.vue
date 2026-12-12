<script setup lang="ts">
import CareItemPanel from './CareItemPanel.vue'

defineProps<{ catId: string; previewLimit?: number }>()
const emit = defineEmits<{ viewAll: [] }>()
</script>

<template>
  <CareItemPanel :cat-id="catId" kind="vaccine" :preview-limit="previewLimit" @view-all="emit('viewAll')" />
</template>
