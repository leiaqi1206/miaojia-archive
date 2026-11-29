<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday, scheduleSummary } from '../dates'
import { navigate } from '../router'
import { currentUser } from '../session'
import type { Reminder } from '../types'

const props = defineProps<{ catId?: string }>()
const reminders = ref<Reminder[]>([])
const loaded = ref(false)
const loadError = ref('')
const formError = ref('')
const doneNote = ref('')
const completingId = ref('')
const completedOn = ref(localToday())
const saving = ref(false)

let loadedFor = ''
const kindPath = { vaccine: 'vaccines', deworm: 'dewormings', visit: 'visits' } as const

async function load() {
  try {
    const query = new URLSearchParams({ today: localToday() })
    if (props.catId) query.set('catId', props.catId)
    reminders.value = await api<Reminder[]>(`/api/reminders?${query.toString()}`)
    loadError.value = ''
  } catch (reason) {
    loadError.value = errorText(reason, '提醒暂时没有读取成功。')
  } finally {
    loaded.value = true
  }
}

watch(() => [props.catId, careRevision.value, currentUser.value?.id], () => {
  if (!currentUser.value) {
    reminders.value = []
    loadError.value = ''
    loaded.value = false
    return
  }
  if (currentUser.value.id !== loadedFor) {
    reminders.value = []
    loaded.value = false
    doneNote.value = ''
    loadedFor = currentUser.value.id
  }
  void load()
}, { immediate: true })

function openComplete(reminder: Reminder) {
  completingId.value = reminder.id
  completedOn.value = localToday()
  formError.value = ''
  doneNote.value = ''
}

async function complete(reminder: Reminder) {
  if (saving.value) return
  if (!completedOn.value) {
    formError.value = '请填写完成日期。'
    return
  }
  saving.value = true
  formError.value = ''
  try {
    const updated = await api<{ nextOn?: string | null; followUpOn?: string | null; intervalUnit: string | null; intervalCount: number | null; leadDays: number }>(
      `/api/cats/${reminder.catId}/${kindPath[reminder.sourceKind]}/${reminder.sourceId}/complete`,
      { method: 'POST', body: { completedOn: completedOn.value } },
    )
    const next = updated.nextOn ?? updated.followUpOn ?? null
    doneNote.value = next
      ? `已标记完成。${scheduleSummary('下一次', next, updated.intervalUnit, updated.intervalCount, updated.leadDays)}`
      : '已标记完成。这一条是只提醒一次的，提醒到此结束。'
    completingId.value = ''
    touchCare()
  } catch (reason) {
    formError.value = errorText(reason, '这次没有标记完成，记录还在。')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="record-section" aria-labelledby="reminder-title">
    <div class="record-heading">
      <h2 id="reminder-title">即将到期</h2>
      <p>只显示已经到了提前提醒日，或已经过了下一次日期的疫苗、驱虫和复诊。</p>
    </div>
    <p v-if="doneNote" class="notice notice-success" role="status">{{ doneNote }}</p>
    <p v-if="loadError" class="field-error" role="alert">{{ loadError }}</p>
    <p v-else-if="!loaded" class="record-empty">正在读取提醒…</p>
    <p v-else-if="!reminders.length" class="record-empty">最近没有快到期或已逾期的事项。</p>
    <article v-for="reminder in reminders" :key="reminder.id" class="record-card">
      <div class="record-card-top">
        <strong>{{ reminder.title }}</strong>
        <span class="pill" :class="reminder.status === 'overdue' ? 'pill-overdue' : 'pill-upcoming'">{{ reminder.status === 'overdue' ? '已逾期' : '即将到期' }}</span>
      </div>
      <p>{{ reminder.catName }} · {{ reminder.catBirthday ? `${formatDate(reminder.catBirthday)}出生` : '生日未填写' }}</p>
      <p>下一次 {{ formatDate(reminder.nextOn) }} · 提前 {{ reminder.leadDays }} 天</p>
      <div class="record-actions">
        <button v-if="!props.catId" class="btn btn-secondary btn-sm" type="button" @click="navigate(`/cats/${encodeURIComponent(reminder.catId)}`)">查看这只猫</button>
        <button class="btn btn-primary btn-sm" type="button" @click="openComplete(reminder)">标记完成</button>
      </div>
      <form v-if="completingId === reminder.id" class="inline-form" novalidate @submit.prevent="complete(reminder)">
        <label :for="`done-${reminder.id}`">完成日期<input :id="`done-${reminder.id}`" v-model="completedOn" type="date" :max="localToday()" required /></label>
        <button class="btn btn-primary btn-sm" type="submit" :disabled="saving">{{ saving ? '正在保存…' : '确认完成' }}</button>
        <p v-if="formError" class="field-error" role="alert">{{ formError }}</p>
      </form>
    </article>
  </section>
</template>
