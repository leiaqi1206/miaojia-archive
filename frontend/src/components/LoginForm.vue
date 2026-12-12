<script setup lang="ts">
import { onMounted, ref } from 'vue'
import BrandMark from './BrandMark.vue'
import { api, errorText } from '../api'
import { navigate } from '../router'
import { saveSession } from '../session'
import type { User } from '../types'

const username = ref('')
const password = ref('')
const showPassword = ref(false)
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
  <section class="auth-shell">
    <div class="auth-card">
      <div class="auth-header">
        <BrandMark class="auth-mark" />
        <p class="eyebrow">进入个人空间</p>
        <h1>登录账号</h1>
        <p>登录后只能查看与管理这个账号里的家庭、猫咪和照护记录。</p>
      </div>

      <form class="auth-form" novalidate @submit.prevent="submit">
        <label class="field" for="login-username">
          <span>用户名</span>
          <input
            id="login-username"
            v-model="username"
            type="text"
            maxlength="20"
            autocomplete="username"
            placeholder="请输入你的用户名"
          />
        </label>

        <label class="field" for="login-password">
          <span>密码</span>
          <div class="password-input-wrap">
            <input
              id="login-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              maxlength="72"
              autocomplete="current-password"
              placeholder="请输入登录密码"
            />
            <button
              class="password-toggle-btn"
              type="button"
              :aria-label="showPassword ? '隐藏密码' : '显示密码'"
              :aria-pressed="showPassword"
              :title="showPassword ? '隐藏密码' : '显示密码'"
              @click="showPassword = !showPassword"
            >
              <svg
                v-if="showPassword"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20C6.5 20 2.73 15.61 1.5 12c.73-2.15 2.13-4.3 4.06-5.88" />
                <path d="M9.9 4.24A10.94 10.94 0 0 1 12 4c5.5 0 9.27 4.39 10.5 8a11.7 11.7 0 0 1-2.16 3.59" />
                <path d="M14.12 14.12a3 3 0 0 1-4.24-4.24" />
                <path d="M3 3l18 18" />
              </svg>
              <svg
                v-else
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M1.5 12C2.73 8.39 6.5 4 12 4s9.27 4.39 10.5 8c-1.23 3.61-5 8-10.5 8S2.73 15.61 1.5 12Z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
            </button>
          </div>
        </label>

        <p v-if="error" class="notice notice-error" role="alert">
          <span>{{ error }}</span>
        </p>

        <button class="btn btn-primary auth-submit" type="submit" :disabled="saving">
          {{ saving ? '正在登录…' : '登录进入档案' }}
        </button>
      </form>

      <div class="auth-footer">
        <span>还没有自己的账号？</span>
        <button class="btn btn-secondary btn-sm" type="button" @click="navigate('/register')">去注册</button>
      </div>
    </div>
  </section>
</template>
