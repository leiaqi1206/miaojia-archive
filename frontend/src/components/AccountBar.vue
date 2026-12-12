<script setup lang="ts">
import { computed } from 'vue'
import { api } from '../api'
import { navigate } from '../router'
import { clearSession, currentUser, userDisplayName } from '../session'

const label = computed(() => userDisplayName(currentUser.value))

const initial = computed(() => {
  const name = label.value.trim()
  return name ? name.charAt(0).toUpperCase() : '猫'
})

const tooltip = computed(() => {
  if (!currentUser.value) return ''
  const nick = (currentUser.value.nickname ?? '').trim()
  return nick ? `${nick} (@${currentUser.value.username})` : currentUser.value.username
})

async function logout() {
  try {
    await api('/api/auth/logout', { method: 'POST' })
  } catch {
    // 本地登录状态仍然退出，避免停在一个已经失效的账号里。
  }
  clearSession()
  navigate('/')
}
</script>

<template>
  <div class="topbar-actions">
    <template v-if="currentUser">
      <span class="user-chip" :title="tooltip">
        <span class="user-avatar" aria-hidden="true">{{ initial }}</span>
        <span class="who">{{ label }}</span>
      </span>
      <button class="btn btn-ghost btn-sm" type="button" @click="logout">退出</button>
    </template>
    <template v-else>
      <button class="btn btn-ghost btn-sm" type="button" @click="navigate('/login')">登录</button>
      <button class="btn btn-primary btn-sm" type="button" @click="navigate('/register')">注册账号</button>
    </template>
  </div>
</template>
