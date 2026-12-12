<script setup lang="ts">
defineProps<{ name: 'profile' | 'weight' | 'vaccine' | 'clinic' }>()
</script>

<template>
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <template v-if="name === 'profile'">
      <rect x="3" y="4" width="18" height="16" rx="3" />
      <circle cx="9.2" cy="10.5" r="2.2" />
      <path d="M6.2 16.5c.7-1.6 1.8-2.2 3-2.2s2.3.6 3 2.2" />
      <path d="M14.8 9.5h3.2M14.8 13h2.4" />
    </template>
    <template v-else-if="name === 'weight'">
      <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
      <path d="M7.5 14.5l3-3 2.3 2.2 3.7-4.2" />
      <circle cx="16.5" cy="9.5" r="1" fill="currentColor" stroke="none" />
    </template>
    <template v-else-if="name === 'vaccine'">
      <path d="M18 3l3 3" />
      <path d="M19.5 4.5l-9.8 9.8a1.5 1.5 0 0 1-2.1 0l-1.9-1.9a1.5 1.5 0 0 1 0-2.1L15.5 4.5" />
      <path d="M12.5 7.5l4 4" />
      <path d="M7.7 14.3L4 18l-1 3 3-1 3.7-3.7" />
    </template>
    <template v-else>
      <path d="M4.5 12h15" />
      <path d="M6 12c0 4.4 2.7 7 6 7s6-2.6 6-7" />
      <path d="M8.5 8.5c0-1.4 1.6-2.5 3.5-2.5s3.5 1.1 3.5 2.5" />
      <path d="M12 6V4.5" />
    </template>
  </svg>
</template>
