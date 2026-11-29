<script setup lang="ts">
import { api } from '../api'
import { navigate } from '../router'
import { clearSession, currentUser } from '../session'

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
      <span class="who">{{ currentUser.username }}</span>
      <button class="btn btn-secondary btn-sm" type="button" @click="logout">退出</button>
    </template>
    <template v-else>
      <button class="btn btn-secondary btn-sm" type="button" @click="navigate('/login')">登录</button>
      <button class="btn btn-secondary btn-sm" type="button" @click="navigate('/register')">注册</button>
    </template>
    <button class="btn btn-primary btn-sm" type="button" @click="navigate(currentUser ? '/cats' : '/login')">我的猫咪</button>
  </div>
</template>
