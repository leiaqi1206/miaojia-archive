<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday } from '../dates'
import { parseCatWeight } from '../catWeight'
import type { WeightRecord } from '../types'

const props = defineProps<{ catId: string }>()
const records = ref<WeightRecord[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const recordedOn = ref(localToday())
const valueKg = ref('')
const saving = ref(false)

async function load() {
  try {
    records.value = await api<WeightRecord[]>(`/api/cats/${props.catId}/weights`)
    error.value = ''
  } catch (reason) {
    error.value = errorText(reason, '体重记录暂时没有读取成功。')
  }
}

watch(() => [props.catId, careRevision.value], () => void load(), { immediate: true })

function startCreate() {
  editing.value = ''
  recordedOn.value = localToday()
  valueKg.value = ''
  error.value = ''
  open.value = true
}

function startEdit(record: WeightRecord) {
  editing.value = record.id
  recordedOn.value = record.recordedOn
  valueKg.value = String(record.valueKg)
  error.value = ''
  open.value = true
}

async function save() {
  if (saving.value) return
  const weight = parseCatWeight(valueKg.value)
  if (weight === null) {
    error.value = '请填写体重。空着不会自动记成一条记录。'
    return
  }
  if (weight === 'invalid') {
    error.value = '体重请填写 0.1 到 15 kg，最多一位小数。'
    return
  }
  if (!recordedOn.value) {
    error.value = '请填写称重日期。'
    return
  }
  saving.value = true
  try {
    const path = editing.value ? `/api/cats/${props.catId}/weights/${editing.value}` : `/api/cats/${props.catId}/weights`
    await api(path, { method: editing.value ? 'PATCH' : 'POST', body: { recordedOn: recordedOn.value, valueKg: String(weight) } })
    open.value = false
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '体重没有保存，你填写的内容还在。')
  } finally {
    saving.value = false
  }
}

async function remove(record: WeightRecord) {
  if (!window.confirm(`确定删除 ${formatDate(record.recordedOn)} 的 ${record.valueKg} kg 吗？`)) return
  try {
    await api(`/api/cats/${props.catId}/weights/${record.id}`, { method: 'DELETE' })
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '删除没有完成，这条记录还在。')
  }
}
</script>

<template>
  <section class="record-section" aria-labelledby="weight-title">
    <div class="record-heading">
      <div><h2 id="weight-title">体重记录</h2><p>每次称重单独保存日期和公斤数。档案上的当前体重不会自动变成一条历史。</p></div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">记一笔体重</button>
    </div>
    <form v-if="open" class="cat-form inline-form" data-form="weight-check" novalidate @submit.prevent="save">
      <div class="form-grid">
        <label class="field" for="weight-date"><span>称重日期</span><input id="weight-date" v-model="recordedOn" type="date" :max="localToday()" required /></label>
        <label class="field" for="weight-value"><span>体重 (kg)</span><input id="weight-value" v-model="valueKg" type="number" min="0.1" max="15" step="0.1" inputmode="decimal" required /></label>
      </div>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在保存…' : '保存体重' }}</button>
      </div>
    </form>
    <p v-if="error && !open" class="field-error" role="alert">{{ error }}</p>
    <p v-if="!records.length" class="record-empty">还没有带日期的体重记录。</p>
    <article v-for="record in records" :key="record.id" class="record-card">
      <div class="record-card-top"><strong>{{ record.valueKg }} kg</strong><span>{{ formatDate(record.recordedOn) }}</span></div>
      <div class="record-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="startEdit(record)">修改</button>
        <button class="text-button" type="button" @click="remove(record)">删除</button>
      </div>
    </article>
  </section>
</template>
