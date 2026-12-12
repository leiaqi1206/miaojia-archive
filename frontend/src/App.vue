<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from 'vue'
import AccountBar from './components/AccountBar.vue'
import BrandMark from './components/BrandMark.vue'
import CatDetail from './components/CatDetail.vue'
import CatForm from './components/CatForm.vue'
import CatList from './components/CatList.vue'
import HomePage from './components/HomePage.vue'
import LoginForm from './components/LoginForm.vue'
import RegisterForm from './components/RegisterForm.vue'
import { TOKEN_KEY } from './api'
import { archiveError, archiveNotice, cats, refreshCats } from './cats'
import { touchCare } from './careRevision'
import { refreshFamilies, resetFamilies } from './families'
import { navigate, selectedId, startNewCat, syncRoute, view } from './router'
import { currentUser, restoreSession } from './session'

function focusMain() {
  document.getElementById('main')?.focus()
}

function onStorage(event: StorageEvent) {
  if (event.key !== TOKEN_KEY) return
  void restoreSession()
}

onMounted(async () => {
  await restoreSession()
  if (currentUser.value) {
    await Promise.all([refreshFamilies(), refreshCats()])
  }
  syncRoute()
  window.addEventListener('hashchange', syncRoute)
  window.addEventListener('storage', onStorage)
})

onBeforeUnmount(() => {
  window.removeEventListener('hashchange', syncRoute)
  window.removeEventListener('storage', onStorage)
})

watch(currentUser, (user, previous) => {
  if (!user) {
    cats.value = []
    resetFamilies()
  } else if (user.id !== previous?.id) {
    void refreshFamilies()
    void refreshCats()
  }
  if (user?.id !== previous?.id) {
    // 换了账号：上一个账号的提示不再显示，页面内容整体重建。
    archiveNotice.value = ''
    archiveError.value = ''
    touchCare()
  }
})

// 保存成功的提示只跟着详情页出现，离开后不再留着；读取失败的提示换页后也清掉。
watch(view, (next) => {
  if (next !== 'detail') archiveNotice.value = ''
  archiveError.value = ''
})
</script>

<template>
  <a class="skip-link" href="#main" @click.prevent="focusMain">跳到主要内容</a>

  <header class="topbar">
    <div class="container topbar-inner">
      <button class="brand" type="button" @click="navigate('/')">
        <BrandMark />
        <span class="brand-text">
          <span class="brand-name">喵家档案</span>
          <span class="brand-sub">Miaojia Archive</span>
        </span>
      </button>

      <nav v-if="currentUser" class="nav" aria-label="主导航">
        <button
          class="nav-link"
          :class="{ 'is-active': view === 'home' }"
          type="button"
          @click="navigate('/')"
        >
          首页概览
        </button>
        <button
          class="nav-link"
          :class="{ 'is-active': view === 'list' || view === 'detail' || view === 'form' }"
          type="button"
          @click="navigate('/cats')"
        >
          我的猫咪
          <span v-if="cats.length" class="nav-badge">{{ cats.length }}</span>
        </button>
      </nav>
      <nav v-else-if="view === 'home'" class="nav" aria-label="页面导航">
        <a class="nav-link" href="#features">核心功能</a>
        <a class="nav-link" href="#steps">使用流程</a>
        <a class="nav-link" href="#start">立即开始</a>
      </nav>

      <div class="topbar-right">
        <AccountBar />
        <button
          v-if="currentUser && view !== 'form'"
          class="btn btn-primary btn-sm"
          type="button"
          @click="startNewCat"
        >
          ＋ 添加猫咪
        </button>
      </div>
    </div>
  </header>

  <main id="main" :key="currentUser?.id ?? 'guest'" class="app-main" tabindex="-1">
    <div class="container">
      <div v-if="archiveError" class="notice notice-error" role="alert">
        <span>{{ archiveError }}</span>
        <button type="button" aria-label="关闭提示" @click="archiveError = ''">×</button>
      </div>
      <div v-if="archiveNotice && view !== 'detail'" class="notice notice-success" role="status">
        <span>{{ archiveNotice }}</span>
        <button type="button" aria-label="关闭提示" @click="archiveNotice = ''">×</button>
      </div>

      <HomePage v-if="view === 'home'" />
      <RegisterForm v-else-if="view === 'register'" />
      <LoginForm v-else-if="view === 'login'" />
      <CatList v-else-if="view === 'list'" />
      <CatForm v-else-if="view === 'form'" />
      <CatDetail v-else :cat-id="selectedId" />
    </div>
  </main>

  <footer class="footer">
    <div class="container footer-inner">
      <span>喵家档案 · 认真记录家里的每一只猫</span>
      <span>个人账号独立保存 · 多家庭管理 · 体重 · 疫苗 · 驱虫 · 就诊 · 饮食</span>
    </div>
  </footer>
</template>
