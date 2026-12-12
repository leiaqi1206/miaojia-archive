<script setup lang="ts">
import { computed, ref } from 'vue'
import { api, errorText } from '../api'
import { refreshCats } from '../cats'
import { readLocalCats, removeLocalCats } from '../localArchives'
import type { Cat } from '../types'

const emit = defineEmits<{ changed: [] }>()
const localCats = ref<Cat[]>(readLocalCats())
const selected = ref<string[]>([])
const hidden = ref(false)
const error = ref('')
const notice = ref('')
const saving = ref(false)
const visible = computed(() => !hidden.value && localCats.value.length > 0)

function reload() {
  localCats.value = readLocalCats()
  selected.value = selected.value.filter((id) => localCats.value.some((cat) => cat.id === id))
}

async function claim() {
  if (saving.value) return
  if (!selected.value.length) {
    error.value = '请先选择要认领的档案。'
    return
  }
  saving.value = true
  error.value = ''
  notice.value = ''
  const done: string[] = []
  try {
    for (const id of selected.value) {
      const cat = localCats.value.find((item) => item.id === id)
      if (!cat) continue
      await api<Cat>('/api/cats/claim', { method: 'POST', body: cat })
      done.push(id)
    }
    removeLocalCats(done)
    reload()
    await refreshCats()
    notice.value = done.length ? `已认领 ${done.length} 份档案。` : '没有档案被认领。'
    emit('changed')
  } catch (reason) {
    if (done.length) removeLocalCats(done)
    reload()
    await refreshCats()
    error.value = errorText(reason, '认领没有完成，还没有成功的档案仍留在这台浏览器里。')
  } finally {
    saving.value = false
  }
}

function dropLocal(id: string) {
  const cat = localCats.value.find((item) => item.id === id)
  if (!cat) return
  if (!window.confirm(`确定把「${cat.name}」从这台浏览器移除吗？如果还没有认领到账号，移除后这里就看不到它了。`)) return
  removeLocalCats([id])
  reload()
  notice.value = '已从这台浏览器移除。账号里已认领的档案不受影响。'
}
</script>

<template>
  <section v-if="visible" class="claim-banner" aria-labelledby="claim-title">
    <div class="claim-banner-head">
      <div>
        <span class="pill pill-amber">本机待归属档案 · {{ localCats.length }} 份</span>
        <h2 id="claim-title" style="margin-top: 8px">认领这台浏览器里的档案</h2>
      </div>
    </div>
    <p>这些档案还没有归到账号。勾选并确认后才会认领；不选或点「暂时不认领」，都不会删除，也不会自动分给别人。</p>

    <ul class="claim-list">
      <li v-for="cat in localCats" :key="cat.id">
        <label>
          <input v-model="selected" type="checkbox" :value="cat.id" />
          <span>{{ cat.name }}</span>
          <small v-if="cat.breed">· {{ cat.breed }}</small>
          <small v-if="cat.birthday">· 生日 {{ cat.birthday }}</small>
        </label>
        <button class="text-button" type="button" @click="dropLocal(cat.id)">从这台浏览器移除</button>
      </li>
    </ul>

    <p v-if="error" class="field-error" role="alert">{{ error }}</p>
    <p v-if="notice" class="field-note" role="status">{{ notice }}</p>

    <div class="form-actions">
      <button class="btn btn-secondary btn-sm" type="button" @click="hidden = true">暂时不认领</button>
      <button class="btn btn-primary btn-sm" type="button" :disabled="saving" @click="claim">
        {{ saving ? '正在认领…' : '认领选中的档案' }}
      </button>
    </div>
  </section>
</template>
