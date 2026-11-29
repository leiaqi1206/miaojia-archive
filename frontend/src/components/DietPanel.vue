<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday } from '../dates'
import type { DietRecord } from '../types'

const props = defineProps<{ catId: string }>()
const records = ref<DietRecord[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const recordedOn = ref(localToday())
const food = ref('')
const amount = ref('')
const unit = ref<'g' | 'ml' | '份'>('g')
const notes = ref('')
const saving = ref(false)

async function load() {
  try {
    records.value = await api<DietRecord[]>(`/api/cats/${props.catId}/diets`)
    error.value = ''
  } catch (reason) {
    error.value = errorText(reason, '饮食记录暂时没有读取成功。')
  }
}

watch(() => [props.catId, careRevision.value], () => void load(), { immediate: true })

function startCreate() {
  editing.value = ''
  recordedOn.value = localToday()
  food.value = ''
  amount.value = ''
  unit.value = 'g'
  notes.value = ''
  error.value = ''
  open.value = true
}

function startEdit(record: DietRecord) {
  editing.value = record.id
  recordedOn.value = record.recordedOn
  food.value = record.food
  amount.value = String(record.amount)
  unit.value = record.unit
  notes.value = record.notes
  error.value = ''
  open.value = true
}

async function save() {
  if (saving.value) return
  if (!recordedOn.value || !food.value.trim() || !String(amount.value ?? '').trim()) {
    error.value = '请填写日期、食物和数量。'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const path = editing.value ? `/api/cats/${props.catId}/diets/${editing.value}` : `/api/cats/${props.catId}/diets`
    await api(path, {
      method: editing.value ? 'PATCH' : 'POST',
      body: { recordedOn: recordedOn.value, food: food.value, amount: amount.value, unit: unit.value, notes: notes.value },
    })
    open.value = false
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '饮食记录没有保存，你填写的内容还在。')
  } finally {
    saving.value = false
  }
}

async function remove(record: DietRecord) {
  if (!window.confirm(`确定删除「${record.food}」这条饮食记录吗？`)) return
  try {
    await api(`/api/cats/${props.catId}/diets/${record.id}`, { method: 'DELETE' })
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '删除没有完成，这条记录还在。')
  }
}
</script>

<template>
  <section class="record-section" aria-labelledby="diet-title">
    <div class="record-heading">
      <div><h2 id="diet-title">饮食记录</h2><p>记下食物、数量和单位。饮食不会产生到期提醒。</p></div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">记一笔饮食</button>
    </div>
    <form v-if="open" class="cat-form inline-form" novalidate @submit.prevent="save">
      <div class="form-grid">
        <label class="field" for="diet-date"><span>日期</span><input id="diet-date" v-model="recordedOn" type="date" :max="localToday()" required /></label>
        <label class="field" for="diet-food"><span>食物</span><input id="diet-food" v-model="food" type="text" maxlength="80" required /></label>
        <label class="field" for="diet-amount"><span>数量</span><input id="diet-amount" v-model="amount" type="number" min="0.01" step="0.01" inputmode="decimal" required /></label>
        <label class="field" for="diet-unit"><span>单位</span>
          <select id="diet-unit" v-model="unit"><option value="g">g</option><option value="ml">ml</option><option value="份">份</option></select>
        </label>
        <label class="field field-wide" for="diet-notes"><span>备注</span><textarea id="diet-notes" v-model="notes" rows="2" maxlength="1000"></textarea></label>
      </div>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在保存…' : '保存饮食' }}</button>
      </div>
    </form>
    <p v-if="error && !open" class="field-error" role="alert">{{ error }}</p>
    <p v-if="!records.length" class="record-empty">还没有饮食记录。</p>
    <article v-for="record in records" :key="record.id" class="record-card">
      <div class="record-card-top"><strong>{{ record.food }}</strong><span>{{ formatDate(record.recordedOn) }}</span></div>
      <p>{{ record.amount }} {{ record.unit }}</p>
      <p v-if="record.notes">{{ record.notes }}</p>
      <div class="record-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="startEdit(record)">修改</button>
        <button class="text-button" type="button" @click="remove(record)">删除</button>
      </div>
    </article>
  </section>
</template>
