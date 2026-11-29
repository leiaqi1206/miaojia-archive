<script setup lang="ts">
import { ref, watch } from 'vue'
import BrandMark from './BrandMark.vue'
import { api, ApiError, errorText } from '../api'
import { decideArchiveSave, matchingNameIds } from '../archiveSave'
import { archiveNotice, cats, refreshCats } from '../cats'
import { parseCatWeight } from '../catWeight'
import { localToday } from '../dates'
import { editingId, navigate } from '../router'
import { currentUser } from '../session'
import type { Cat } from '../types'

type CatForm = {
  name: string
  photo: string
  breed: string
  birthday: string
  gender: string
  weight: string
  personality: string
  notes: string
}

const emptyForm = (): CatForm => ({
  name: '', photo: '', breed: '', birthday: '', gender: '', weight: '', personality: '', notes: '',
})

const form = ref<CatForm>(emptyForm())
const nameError = ref('')
const weightError = ref('')
const photoError = ref('')
const storageError = ref('')
const isSaving = ref(false)
const isReadingPhoto = ref(false)
const loadedId = ref('')
const missing = ref(false)

function toForm(cat: Cat): CatForm {
  return {
    name: cat.name,
    photo: cat.photo,
    breed: cat.breed,
    birthday: cat.birthday,
    gender: cat.gender,
    weight: cat.weight == null ? '' : String(cat.weight),
    personality: cat.personality,
    notes: cat.notes,
  }
}

let formLoad = 0

watch(editingId, async (id) => {
  const load = ++formLoad
  nameError.value = ''
  weightError.value = ''
  photoError.value = ''
  storageError.value = ''
  missing.value = false
  if (!id) {
    loadedId.value = ''
    form.value = emptyForm()
    return
  }
  try {
    const loaded = await api<Cat>(`/api/cats/${id}`)
    if (load !== formLoad) return
    form.value = toForm(loaded)
    loadedId.value = id
  } catch (error) {
    if (load !== formLoad) return
    loadedId.value = ''
    if (error instanceof ApiError && error.status === 404) missing.value = true
    else storageError.value = errorText(error, '原来的档案读取失败，没有另存为一份新档案。')
  }
}, { immediate: true })

function clearPhoto() {
  form.value.photo = ''
  photoError.value = ''
  const input = document.getElementById('cat-photo') as HTMLInputElement | null
  if (input) input.value = ''
}

function isValidImage(file: File) {
  return file.type === 'image/jpeg' || file.type === 'image/png' || file.type === 'image/webp' || file.type === 'image/gif'
}

function readPhoto(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  photoError.value = ''
  if (!file) return
  if (!isValidImage(file)) {
    photoError.value = '请选择 JPG、PNG、WebP 或 GIF 图片。'
    input.value = ''
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    photoError.value = '图片请小于 8 MB。'
    input.value = ''
    return
  }
  isReadingPhoto.value = true
  const reader = new FileReader()
  reader.onload = () => {
    const source = new Image()
    source.onload = () => {
      const scale = Math.min(1, 1000 / Math.max(source.width, source.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.max(1, Math.round(source.width * scale))
      canvas.height = Math.max(1, Math.round(source.height * scale))
      const context = canvas.getContext('2d')
      if (!context) photoError.value = '暂时无法处理这张图片，请换一张试试。'
      else {
        context.drawImage(source, 0, 0, canvas.width, canvas.height)
        form.value.photo = canvas.toDataURL('image/jpeg', 0.82)
      }
      isReadingPhoto.value = false
    }
    source.onerror = () => {
      photoError.value = '图片读取失败，请换一张试试。'
      isReadingPhoto.value = false
    }
    source.src = String(reader.result)
  }
  reader.onerror = () => {
    photoError.value = '图片读取失败，请换一张试试。'
    isReadingPhoto.value = false
  }
  reader.readAsDataURL(file)
}

async function saveCat() {
  const roster = loadedId.value ? [{ id: loadedId.value }, ...cats.value] : cats.value
  const decision = decideArchiveSave(editingId.value, isSaving.value, roster)
  if (decision.action === 'ignore-in-flight') {
    storageError.value = '这份档案正在保存，请不要重复提交。'
    return
  }
  nameError.value = ''
  weightError.value = ''
  photoError.value = ''
  storageError.value = ''
  const name = form.value.name.trim()
  if (!name) {
    nameError.value = '请填写猫咪名字。'
    document.getElementById('cat-name')?.focus()
    return
  }
  const weight = parseCatWeight(form.value.weight)
  if (weight === 'invalid') {
    weightError.value = '体重请填写 0.1 到 15 kg，最多一位小数。'
    document.getElementById('cat-weight')?.focus()
    return
  }
  if (isReadingPhoto.value) {
    photoError.value = '照片还在处理中，请稍等一下。'
    return
  }
  if (decision.action === 'missing-original') {
    storageError.value = '原来的档案已经不在，没有另存为一份新档案。'
    return
  }
  if (decision.action === 'create' && matchingNameIds(name, cats.value).length > 0) {
    const confirmed = window.confirm(`已经有叫「${name}」的档案。同名不一定是同一只猫。确定要再保存一份新档案吗？`)
    if (!confirmed) return
  }

  const payload = { ...form.value, name, weight }
  isSaving.value = true
  try {
    const saved = decision.action === 'update'
      ? await api<Cat>(`/api/cats/${decision.id}`, { method: 'PATCH', body: payload })
      : await api<Cat>('/api/cats', { method: 'POST', body: payload })
    editingId.value = saved.id
    // 新建保存后，把这一格历史记录从「新建」改成「编辑这一份」，后退回来继续改的就是它，ID 不变。
    if (decision.action === 'create') window.history.replaceState(null, '', `#/cats/${encodeURIComponent(saved.id)}/edit`)
    archiveNotice.value = decision.action === 'update' ? '修改已保存。' : '档案已保存。'
    await refreshCats()
    navigate(`/cats/${encodeURIComponent(saved.id)}`)
  } catch (error) {
    storageError.value = errorText(error, '保存没有完成，你填写的内容还在。')
    if (storageError.value.includes('找不到')) {
      storageError.value = '原来的档案已经不在，没有另存为一份新档案。'
    }
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <h1>请先登录</h1>
    <p>登录后才能建立或修改猫咪档案。</p>
    <button class="btn btn-primary" type="button" @click="navigate('/login')">登录</button>
  </section>
  <section v-else-if="missing" class="empty-state">
    <h1>找不到这份档案</h1>
    <p>它可能已经被删除，或者不属于当前登录的账号。这里不会新建一份来代替它。</p>
    <button class="btn btn-primary" type="button" @click="navigate('/cats')">返回猫咪列表</button>
  </section>
  <template v-else>
    <button class="back-home-link form-back" type="button" @click="navigate(editingId ? `/cats/${encodeURIComponent(editingId)}` : '/cats')">← {{ editingId ? '返回档案' : '返回猫咪列表' }}</button>
    <div class="archive-heading form-heading">
      <div>
        <p class="eyebrow">{{ editingId ? '更新家庭成员资料' : '新的家庭成员' }}</p>
        <h1>{{ editingId ? '编辑猫咪档案' : '创建猫咪档案' }}</h1>
        <p class="archive-subtitle">带 <span class="required-mark">*</span> 的项目需要填写，其他信息之后也可以补充。</p>
      </div>
    </div>
    <form class="cat-form" novalidate @submit.prevent="saveCat">
      <section class="form-section">
        <div class="form-section-heading"><span>01</span><div><h2>基本资料</h2><p>先告诉我们它是谁。</p></div></div>
        <div class="form-grid">
          <label class="field field-required" for="cat-name"><span>猫咪名字 <b>*</b></span><input id="cat-name" v-model="form.name" type="text" maxlength="40" autocomplete="off" placeholder="例如：小橘" :aria-invalid="Boolean(nameError)" /><small v-if="nameError" id="name-error" class="field-error">{{ nameError }}</small></label>
          <label class="field" for="cat-breed"><span>品种</span><input id="cat-breed" v-model="form.breed" type="text" maxlength="60" placeholder="例如：中华田园猫" /></label>
          <label class="field" for="cat-birthday"><span>生日</span><input id="cat-birthday" v-model="form.birthday" type="date" :max="localToday()" /></label>
          <label class="field" for="cat-gender"><span>性别</span><select id="cat-gender" v-model="form.gender"><option value="">暂不填写</option><option value="公猫">公猫</option><option value="母猫">母猫</option><option value="未知">不确定</option></select></label>
          <label class="field" for="cat-weight"><span>当前体重 (kg)</span><input id="cat-weight" v-model="form.weight" type="number" inputmode="decimal" min="0.1" max="15" step="0.1" placeholder="例如：4.5" :aria-invalid="Boolean(weightError)" /><small id="weight-hint">选填，范围 0.1–15 kg，最多一位小数。这里不产生带日期的体重历史。</small><small v-if="weightError" id="weight-error" class="field-error">{{ weightError }}</small></label>
          <label class="field field-wide" for="cat-personality"><span>性格关键词</span><input id="cat-personality" v-model="form.personality" type="text" maxlength="100" placeholder="例如：亲人、爱晒太阳、胆子小" /></label>
        </div>
      </section>
      <section class="form-section">
        <div class="form-section-heading"><span>02</span><div><h2>照片和备注</h2><p>留下它最可爱的样子，也记下需要注意的事。</p></div></div>
        <div class="form-grid">
          <div class="field field-wide"><span>猫咪照片</span>
            <div class="photo-picker">
              <div class="photo-preview"><img v-if="form.photo" :src="form.photo" :alt="`${form.name || '猫咪'}照片预览`" /><BrandMark v-else class="photo-placeholder-icon" /></div>
              <div class="photo-picker-copy">
                <input id="cat-photo" class="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp,image/gif" :disabled="isReadingPhoto" @change="readPhoto" />
                <label class="btn btn-secondary photo-upload" for="cat-photo">{{ isReadingPhoto ? '正在处理照片…' : form.photo ? '更换照片' : '选择一张照片' }}</label>
                <small>支持 JPG、PNG、WebP 或 GIF，最大 8 MB。保存后会留在账号里。</small>
                <button v-if="form.photo" class="text-button" type="button" @click="clearPhoto">移除照片</button>
                <small v-if="photoError" class="field-error">{{ photoError }}</small>
              </div>
            </div>
          </div>
          <label class="field field-wide" for="cat-notes"><span>想记下的话</span><textarea id="cat-notes" v-model="form.notes" rows="4" maxlength="1000" placeholder="喜欢吃什么、有什么小习惯，或者需要留心的事情…"></textarea><small>{{ form.notes.length }}/1000</small></label>
        </div>
      </section>
      <div v-if="storageError" class="notice notice-error form-notice" role="alert"><span>{{ storageError }}</span><button type="button" aria-label="关闭提示" @click="storageError = ''">×</button></div>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" :disabled="isSaving" @click="navigate(editingId ? `/cats/${encodeURIComponent(editingId)}` : '/cats')">取消</button>
        <button class="btn btn-primary" type="submit" :disabled="isSaving || isReadingPhoto">{{ isSaving ? '正在保存…' : editingId ? '保存修改' : '保存档案' }}</button>
      </div>
    </form>
  </template>
</template>
