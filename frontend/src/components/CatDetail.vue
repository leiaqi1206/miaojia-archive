<script setup lang="ts">
import { ref, watch } from 'vue'
import BrandMark from './BrandMark.vue'
import DietPanel from './DietPanel.vue'
import DewormPanel from './DewormPanel.vue'
import ReminderList from './ReminderList.vue'
import VaccinePanel from './VaccinePanel.vue'
import VisitPanel from './VisitPanel.vue'
import WeightPanel from './WeightPanel.vue'
import { api, errorText } from '../api'
import { archiveNotice, refreshCats } from '../cats'
import { formatDate } from '../dates'
import { navigate } from '../router'
import { currentUser } from '../session'
import type { Cat } from '../types'

const props = defineProps<{ catId: string }>()
const cat = ref<Cat | null>(null)
const missing = ref(false)
const error = ref('')

async function load() {
  if (!currentUser.value) return
  try {
    cat.value = await api<Cat>(`/api/cats/${props.catId}`)
    missing.value = false
    error.value = ''
  } catch (reason) {
    cat.value = null
    missing.value = true
    error.value = errorText(reason, '找不到这份档案。')
  }
}

watch(() => [props.catId, currentUser.value?.id], () => void load(), { immediate: true })

async function removeCat() {
  if (!cat.value || !window.confirm(`确定删除「${cat.value.name}」的档案吗？删除后无法恢复。`)) return
  try {
    await api(`/api/cats/${props.catId}`, { method: 'DELETE' })
    await refreshCats()
    navigate('/cats')
  } catch (reason) {
    error.value = errorText(reason, '删除没有保存成功，请稍后重试。')
  }
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <h1>请先登录</h1>
    <p>退出之后不能继续查看猫咪档案。</p>
    <button class="btn btn-primary" type="button" @click="navigate('/login')">登录</button>
  </section>
  <template v-else-if="cat">
    <button class="back-home-link form-back" type="button" @click="navigate('/cats')">← 返回猫咪列表</button>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <p v-if="archiveNotice" class="notice notice-success" role="status">{{ archiveNotice }}</p>
    <section class="cat-detail">
      <div class="detail-photo">
        <img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" />
        <BrandMark v-else class="detail-placeholder-icon" />
        <div class="detail-photo-tape" aria-hidden="true"></div>
      </div>
      <div class="detail-content">
        <p class="eyebrow">喵家档案 · 家庭成员</p>
        <h1>{{ cat.name }}</h1>
        <p class="detail-breed">{{ cat.breed || '品种未填写' }}<template v-if="cat.birthday"> · {{ formatDate(cat.birthday) }}出生</template></p>
        <dl class="detail-fields">
          <div><dt>生日</dt><dd>{{ formatDate(cat.birthday) }}</dd></div>
          <div><dt>性别</dt><dd>{{ cat.gender || '还没有填写' }}</dd></div>
          <div><dt>当前体重</dt><dd>{{ cat.weight == null ? '还没有填写' : `${cat.weight} kg` }}</dd></div>
          <div class="detail-field-wide"><dt>性格关键词</dt><dd>{{ cat.personality || '还没有填写' }}</dd></div>
          <div class="detail-field-wide"><dt>想记下的话</dt><dd class="detail-notes">{{ cat.notes || '还没有留下备注。之后可以在编辑档案时补充。' }}</dd></div>
        </dl>
        <p class="detail-updated">当前体重没有单独的称重日期。带日期的变化记在下面的体重记录里。</p>
        <div class="detail-actions">
          <button class="btn btn-primary" type="button" @click="navigate(`/cats/${encodeURIComponent(cat.id)}/edit`)">编辑档案</button>
          <button class="btn btn-secondary" type="button" @click="navigate('/cats')">查看其他猫咪</button>
          <button class="text-button delete-button" type="button" @click="removeCat">删除档案</button>
        </div>
      </div>
    </section>
    <div class="care-stack">
      <ReminderList :cat-id="cat.id" />
      <WeightPanel :cat-id="cat.id" />
      <VaccinePanel :cat-id="cat.id" />
      <DewormPanel :cat-id="cat.id" />
      <VisitPanel :cat-id="cat.id" />
      <DietPanel :cat-id="cat.id" />
    </div>
  </template>
  <section v-else-if="missing" class="empty-state detail-missing">
    <h2>找不到这份档案</h2>
    <p>{{ error || '它可能已经被删除，或属于别的账号。' }}</p>
    <button class="btn btn-primary" type="button" @click="navigate('/cats')">返回猫咪列表</button>
  </section>
</template>
