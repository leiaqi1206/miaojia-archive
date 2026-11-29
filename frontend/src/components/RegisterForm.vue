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

onMounted(() => document.getElementById('register-username')?.focus())

async function submit() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    const result = await api<{ token: string; user: User }>('/api/auth/register', {
      method: 'POST',
      auth: false,
      body: { username: username.value, password: password.value },
    })
    saveSession(result.token, result.user)
    navigate('/cats')
  } catch (reason) {
    error.value = errorText(reason, '注册没有完成，请稍后再试。')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="auth-panel">
    <p class="eyebrow">建立账号</p>
    <h1>注册</h1>
    <p class="archive-subtitle">用户名和密码只属于你。注册成功后会进入你自己的猫咪档案。</p>
    <form class="cat-form auth-form" novalidate @submit.prevent="submit">
      <label class="field" for="register-username">
        <span>用户名</span>
        <input id="register-username" v-model="username" type="text" maxlength="20" autocomplete="username" />
      </label>
      <label class="field" for="register-password">
        <span>密码</span>
        <input id="register-password" v-model="password" type="password" maxlength="72" autocomplete="new-password" />
        <small>至少 8 位。页面和保存的资料都不会显示密码。</small>
      </label>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="navigate('/login')">已有账号，去登录</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在注册…' : '注册' }}</button>
      </div>
    </form>
  </section>
</template>
