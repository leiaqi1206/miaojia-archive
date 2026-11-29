<script setup lang="ts">
import { ref, watch } from 'vue'
import ScheduleFields from './ScheduleFields.vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { emptySchedule, formatDate, scheduleSummary, schedulePayload } from '../dates'
import type { ScheduleInput, VisitRecord } from '../types'

const props = defineProps<{ catId: string }>()
const records = ref<VisitRecord[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const visitedOn = ref('')
const symptoms = ref('')
const diagnosis = ref('')
const medication = ref('')
const schedule = ref<ScheduleInput>(emptySchedule())
const saving = ref(false)

async function load() {
  try {
    records.value = await api<VisitRecord[]>(`/api/cats/${props.catId}/visits`)
    error.value = ''
  } catch (reason) {
    error.value = errorText(reason, '就诊记录暂时没有读取成功。')
  }
}

watch(() => [props.catId, careRevision.value], () => void load(), { immediate: true })

function startCreate() {
  editing.value = ''
  visitedOn.value = ''
  symptoms.value = ''
  diagnosis.value = ''
  medication.value = ''
  schedule.value = emptySchedule()
  error.value = ''
  open.value = true
}

function startEdit(record: VisitRecord) {
  editing.value = record.id
  visitedOn.value = record.visitedOn
  symptoms.value = record.symptoms
  diagnosis.value = record.diagnosis
  medication.value = record.medication
  schedule.value = {
    nextOn: record.followUpOn ?? '',
    intervalUnit: record.intervalUnit ?? '',
    intervalCount: record.intervalCount == null ? '1' : String(record.intervalCount),
    leadDays: String(record.leadDays ?? 7),
  }
  error.value = ''
  open.value = true
}

async function save() {
  if (saving.value) return
  if (!visitedOn.value || (!symptoms.value.trim() && !diagnosis.value.trim() && !medication.value.trim())) {
    error.value = '请填写就诊日期，并至少写下症状、诊断或用药备注。'
    return
  }
  saving.value = true
  error.value = ''
  const timing = schedulePayload(schedule.value)
  try {
    const path = editing.value ? `/api/cats/${props.catId}/visits/${editing.value}` : `/api/cats/${props.catId}/visits`
    await api(path, {
      method: editing.value ? 'PATCH' : 'POST',
      body: {
        visitedOn: visitedOn.value,
        symptoms: symptoms.value,
        diagnosis: diagnosis.value,
        medication: medication.value,
        followUpOn: timing.nextOn,
        intervalUnit: timing.intervalUnit,
        intervalCount: timing.intervalCount,
        leadDays: timing.leadDays,
      },
    })
    open.value = false
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '就诊记录没有保存，你填写的内容还在。')
  } finally {
    saving.value = false
  }
}

async function remove(record: VisitRecord) {
  if (!window.confirm('确定删除这条就诊记录吗？未完成的复诊提醒会一起删除。')) return
  try {
    await api(`/api/cats/${props.catId}/visits/${record.id}`, { method: 'DELETE' })
    touchCare()
  } catch (reason) {
    error.value = errorText(reason, '删除没有完成，这条记录还在。')
  }
}
</script>

<template>
  <section class="record-section" aria-labelledby="visit-title">
    <div class="record-heading">
      <div><h2 id="visit-title">就诊记录</h2><p>有复诊日期时才会出现提醒。没有复诊安排的看病记录只保留资料。</p></div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">记一次就诊</button>
    </div>
    <form v-if="open" class="cat-form inline-form" novalidate @submit.prevent="save">
      <div class="form-grid">
        <label class="field" for="visit-date"><span>就诊日期</span><input id="visit-date" v-model="visitedOn" type="date" required /></label>
        <label class="field field-wide" for="visit-symptoms"><span>症状</span><textarea id="visit-symptoms" v-model="symptoms" rows="2" maxlength="1000"></textarea></label>
        <label class="field field-wide" for="visit-diagnosis"><span>诊断</span><textarea id="visit-diagnosis" v-model="diagnosis" rows="2" maxlength="1000"></textarea></label>
        <label class="field field-wide" for="visit-medication"><span>用药备注</span><textarea id="visit-medication" v-model="medication" rows="2" maxlength="1000"></textarea></label>
        <ScheduleFields prefix="visit" label="复诊日期" v-model:next-on="schedule.nextOn" v-model:interval-unit="schedule.intervalUnit" v-model:interval-count="schedule.intervalCount" v-model:lead-days="schedule.leadDays" />
      </div>
      <p v-if="error" class="field-error" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary" type="submit" :disabled="saving">{{ saving ? '正在保存…' : '保存就诊' }}</button>
      </div>
    </form>
    <p v-if="error && !open" class="field-error" role="alert">{{ error }}</p>
    <p v-if="!records.length" class="record-empty">还没有就诊记录。</p>
    <article v-for="record in records" :key="record.id" class="record-card">
      <div class="record-card-top"><strong>{{ formatDate(record.visitedOn) }}</strong></div>
      <p v-if="record.symptoms">症状：{{ record.symptoms }}</p>
      <p v-if="record.diagnosis">诊断：{{ record.diagnosis }}</p>
      <p v-if="record.medication">用药：{{ record.medication }}</p>
      <p v-if="record.followUpOn">{{ scheduleSummary('复诊', record.followUpOn, record.intervalUnit, record.intervalCount, record.leadDays) }}</p>
      <p v-else>没有复诊安排，所以不会提醒。</p>
      <p v-for="(done, index) in record.completions" :key="`${record.id}-${index}`">已于 {{ formatDate(done.completedOn) }} 完成</p>
      <div class="record-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="startEdit(record)">修改</button>
        <button class="text-button" type="button" @click="remove(record)">删除</button>
      </div>
    </article>
  </section>
</template>
