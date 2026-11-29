<script setup lang="ts">
import { computed, ref } from 'vue'
import BrandMark from './BrandMark.vue'
import ClaimPanel from './ClaimPanel.vue'
import { cats } from '../cats'
import { formatDate } from '../dates'
import { readLocalCats } from '../localArchives'
import { navigate, startNewCat } from '../router'
import { currentUser } from '../session'
import type { Cat } from '../types'

const search = ref('')
const localCount = ref(readLocalCats().length)
const visibleCats = computed(() => {
  const query = search.value.trim().toLocaleLowerCase()
  if (!query) return cats.value
  return cats.value.filter((cat) => `${cat.name} ${cat.breed}`.toLocaleLowerCase().includes(query))
})

function openCat(cat: Cat) {
  navigate(`/cats/${encodeURIComponent(cat.id)}`)
}

function recount() {
  localCount.value = readLocalCats().length
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <p class="eyebrow">我的猫咪</p>
    <h1>请先登录</h1>
    <p>登录后才能查看这个账号里的档案。{{ localCount ? `这台浏览器里还有 ${localCount} 份尚未认领的档案，登录后可以选择认领。` : '' }}</p>
    <div class="form-actions">
      <button class="btn btn-secondary" type="button" @click="navigate('/register')">注册</button>
      <button class="btn btn-primary" type="button" @click="navigate('/login')">登录</button>
    </div>
  </section>

  <template v-else>
    <ClaimPanel @changed="recount" />
    <div class="archive-heading">
      <div>
        <p class="eyebrow">我的家庭成员</p>
        <h1>猫咪档案</h1>
        <p class="archive-subtitle">{{ cats.length ? `家里有 ${cats.length} 只猫咪` : '这个账号里还没有猫咪，先从名字开始。' }}</p>
      </div>
      <button class="btn btn-primary" type="button" @click="startNewCat">＋ 创建猫咪档案</button>
    </div>

    <div v-if="cats.length" class="archive-toolbar">
      <label class="search-box"><span aria-hidden="true">⌕</span><input v-model="search" type="search" placeholder="搜索名字或品种" aria-label="搜索猫咪名字或品种" /></label>
      <span class="record-count">{{ visibleCats.length }} 份档案</span>
    </div>

    <div v-if="cats.length && visibleCats.length" class="cat-grid">
      <button v-for="cat in visibleCats" :key="cat.id" class="cat-card" type="button" @click="openCat(cat)">
        <div class="cat-card-photo">
          <img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" />
          <span v-else class="cat-placeholder" aria-hidden="true"><BrandMark /></span>
          <span class="photo-label">家庭档案</span>
        </div>
        <span class="cat-card-body">
          <strong>{{ cat.name }}</strong>
          <span>{{ cat.breed || '品种未填写' }}</span>
          <span class="cat-card-meta">{{ cat.gender || '性别未填写' }}<template v-if="cat.birthday"> · {{ formatDate(cat.birthday) }}出生</template><template v-if="cat.weight != null"> · {{ cat.weight }} kg</template></span>
        </span>
        <span class="cat-card-arrow" aria-hidden="true">↗</span>
      </button>
      <button class="cat-add-card" type="button" @click="startNewCat"><span>＋</span><strong>添加另一只猫</strong><small>继续为家人建立档案</small></button>
    </div>

    <section v-else-if="cats.length" class="empty-state compact-empty">
      <span class="empty-icon" aria-hidden="true">⌕</span>
      <h2>没有找到这只猫</h2>
      <p>试试其他名字或品种。</p>
    </section>

    <section v-else class="empty-state">
      <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
      <p class="eyebrow">第一份家庭档案</p>
      <h2>还没有猫咪档案</h2>
      <p>从名字开始，慢慢补上照片、生日和它的小习惯。</p>
      <button class="btn btn-primary" type="button" @click="startNewCat">创建第一份档案</button>
    </section>
  </template>
  <button class="back-home-link" type="button" @click="navigate('/')">← 返回首页</button>
</template>
