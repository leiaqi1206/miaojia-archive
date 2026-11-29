<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, errorText } from '../api'
import { navigate } from '../router'
import { saveSession } from '../session'
import type { User } from '../types'

const username = ref('')
const password = ref('')
const error = ref('')
const saving = ref(false)

onMounted(() => document.getElementById('login-username')?.focus())

async function submit() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    const result = await api<{ token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      auth: false,
      body: { username: username.value, password: password.value },
    })
    saveSession(result.token, result.user)
    navigate('/cats')
  } catch (reason) {
    error.value = errorText(reason, '登录没有完成，请稍后再试。')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="auth-panel">
    <p class="eyebrow">进入账号</p>
    <h1>登录</h1>
    <p class="archive-subtitle">登录后只能看到这个账号里的猫咪和记录。</p>
    <form class="cat-form auth-form" novalidate @submit.prevent="submit">
      <label class="field" for="login-username">
        <span>用户名</span>
        <input id="login-username" v-model="username" type="text" maxlength="20" autocomplete="username" />
      </label>
      <label class="field" for="login-password">
        <span>密码</span>
        <input id="login-password" v-model="password" type="password" maxlength="72" autocomplete="current-password" />
      </label>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="navigate('/register')">没有账号，去注册</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在登录…' : '登录' }}</button>
      </div>
    </form>
  </section>
</template>
