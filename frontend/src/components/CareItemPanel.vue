<script setup lang="ts">
import { ref, watch } from 'vue'
import ScheduleFields from './ScheduleFields.vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { emptySchedule, formatDate, scheduleSummary, schedulePayload } from '../dates'
import type { DatedCare, ScheduleInput } from '../types'

const props = defineProps<{ catId: string; kind: 'vaccine' | 'deworm' }>()
const records = ref<DatedCare[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const item = ref('')
const givenOn = ref('')
const notes = ref('')
const schedule = ref<ScheduleInput>(emptySchedule())
const saving = ref(false)

const copy = {
  vaccine: { title: '疫苗记录', item: '接种项目', date: '接种日期', action: '记一笔疫苗', path: 'vaccines' },
  deworm: { title: '驱虫记录', item: '项目或用药', date: '驱虫日期', action: '记一笔驱虫', path: 'dewormings' },
} as const

async function load() {
  try {
    records.value = await api<DatedCare[]>(`/api/cats/${props.catId}/${copy[props.kind].path}`)
    error.value = ''
  } catch (reason) {
    error.value = errorText(reason, '记录暂时没有读取成功。')
  }
}

watch(() => [props.catId, props.kind, careRevision.value], () => void load(), { immediate: true })

function startCreate() {
  editing.value = ''
  item.value = ''
  givenOn.value = ''
  notes.value = ''
  schedule.value = emptySchedule()
  error.value = ''
  open.value = true
}

function startEdit(record: DatedCare) {
  editing.value = record.id
  item.value = record.item
  givenOn.value = record.givenOn
  notes.value = record.notes
  schedule.value = {
    nextOn: record.nextOn ?? '',
    intervalUnit: record.intervalUnit ?? '',
    intervalCount: record.intervalCount == null ? '1' : String(record.intervalCount),
    leadDays: String(record.leadDays ?? 7),
  }
  error.value = ''
  open.value = true
}

async function save() {
  if (saving.value) return
  if (!item.value.trim() || !givenOn.value) {
    error.value = `请填写${copy[props.kind].item}和${copy[props.kind].date}。`
    return
  }
  saving.value = true
  error.value = ''
  try {
    const path = editing.value
      ? `/api/cats/${props.catId}/${copy[props.kind].path}/${editing.value}`
      : `/api/cats/${props.catId}/${copy[props.kind].path}`
    await api(path, {
      method: editing.value ? 'PATCH' : 'POST',
      body: { item: item.value, givenOn: givenOn.value, notes: notes.value, ...schedulePayload(schedule.value) },
    })
    open.value = false
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '没有保存成功，你填写的内容还在。')
  } finally {
    saving.value = false
  }
}

async function remove(record: DatedCare) {
  if (!window.confirm(`确定删除「${record.item}」吗？未完成的提醒会一起删除。`)) return
  try {
    await api(`/api/cats/${props.catId}/${copy[props.kind].path}/${record.id}`, { method: 'DELETE' })
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '删除没有完成，这条记录还在。')
  }
}
</script>

<template>
  <section class="record-section" :aria-labelledby="`${kind}-title`">
    <div class="record-heading">
      <div><h2 :id="`${kind}-title`">{{ copy[kind].title }}</h2><p>保存后可以在这只猫下面修改或删除。</p></div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">{{ copy[kind].action }}</button>
    </div>
    <form v-if="open" class="cat-form inline-form" novalidate @submit.prevent="save">
      <div class="form-grid">
        <label class="field" :for="`${kind}-item`"><span>{{ copy[kind].item }}</span><input :id="`${kind}-item`" v-model="item" type="text" maxlength="80" required /></label>
        <label class="field" :for="`${kind}-date`"><span>{{ copy[kind].date }}</span><input :id="`${kind}-date`" v-model="givenOn" type="date" required /></label>
        <ScheduleFields :prefix="kind" v-model:next-on="schedule.nextOn" v-model:interval-unit="schedule.intervalUnit" v-model:interval-count="schedule.intervalCount" v-model:lead-days="schedule.leadDays" />
        <label class="field field-wide" :for="`${kind}-notes`"><span>备注</span><textarea :id="`${kind}-notes`" v-model="notes" rows="3" maxlength="1000"></textarea></label>
      </div>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在保存…' : '保存' }}</button>
      </div>
    </form>
    <p v-if="error && !open" class="field-error" role="alert">{{ error }}</p>
    <p v-if="!records.length" class="record-empty">还没有{{ copy[kind].title }}。</p>
    <article v-for="record in records" :key="record.id" class="record-card">
      <div class="record-card-top"><strong>{{ record.item }}</strong><span>{{ formatDate(record.givenOn) }}</span></div>
      <p v-if="record.nextOn">{{ scheduleSummary('下一次', record.nextOn, record.intervalUnit, record.intervalCount, record.leadDays) }}</p>
      <p v-else>没有下一次安排，所以不会提醒。</p>
      <p v-if="record.notes">{{ record.notes }}</p>
      <p v-for="(done, index) in record.completions" :key="`${record.id}-${index}`">已于 {{ formatDate(done.completedOn) }} 完成</p>
      <div class="record-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="startEdit(record)">修改</button>
        <button class="text-button" type="button" @click="remove(record)">删除</button>
      </div>
    </article>
  </section>
</template>
