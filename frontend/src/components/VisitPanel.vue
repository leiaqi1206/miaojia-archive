<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import ScheduleFields from './ScheduleFields.vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { emptySchedule, formatDate, schedulePayload, scheduleSummary } from '../dates'
import type { ScheduleInput, VisitRecord } from '../types'

const props = defineProps<{ catId: string; previewLimit?: number }>()
const emit = defineEmits<{ viewAll: [] }>()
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
const page = ref(1)
const fullPageSize = 10

const isPreview = computed(
  () => typeof props.previewLimit === 'number' && props.previewLimit > 0,
)

const hasHiddenInPreview = computed(
  () => isPreview.value && records.value.length > (props.previewLimit ?? 0),
)

const totalPages = computed(() => Math.max(1, Math.ceil(records.value.length / fullPageSize)))

const displayedRecords = computed(() => {
  if (isPreview.value) {
    return records.value.slice(0, props.previewLimit)
  }
  const safePage = Math.min(page.value, totalPages.value)
  const start = (safePage - 1) * fullPageSize
  return records.value.slice(start, start + fullPageSize)
})

watch(
  () => [props.catId, props.previewLimit],
  () => {
    page.value = 1
  },
)

watch(totalPages, (max) => {
  if (page.value > max) page.value = max
})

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
    const path = editing.value
      ? `/api/cats/${props.catId}/visits/${editing.value}`
      : `/api/cats/${props.catId}/visits`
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
  <section class="record-card-panel" aria-labelledby="visit-title">
    <div class="record-panel-head">
      <div class="record-panel-title-wrap">
        <div class="record-panel-title-row">
          <h2 id="visit-title">就诊记录</h2>
          <span v-if="records.length" class="pill pill-neutral tabular">{{ records.length }} 条</span>
        </div>
        <p class="record-panel-desc">填写复诊日期后才会生成提醒；没有复诊安排的看病记录仅保留病历资料。</p>
      </div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">＋ 记一次就诊</button>
    </div>

    <form
      v-if="open"
      class="inline-drawer"
      style="margin-top: 18px"
      novalidate
      @submit.prevent="save"
    >
      <div class="inline-drawer-head">
        <h3>{{ editing ? '修改就诊记录' : '新增就诊记录' }}</h3>
        <button class="btn btn-ghost btn-xs" type="button" @click="open = false">关闭</button>
      </div>
      <div class="form-grid">
        <label class="field" for="visit-date">
          <span>就诊日期 <b>*</b></span>
          <input id="visit-date" v-model="visitedOn" type="date" required />
        </label>
        <label class="field field-wide" for="visit-symptoms">
          <span>症状表现</span>
          <textarea
            id="visit-symptoms"
            v-model="symptoms"
            rows="2"
            maxlength="1000"
            placeholder="例如：食欲下降、偶发打喷嚏…"
          ></textarea>
        </label>
        <label class="field field-wide" for="visit-diagnosis">
          <span>医生诊断</span>
          <textarea
            id="visit-diagnosis"
            v-model="diagnosis"
            rows="2"
            maxlength="1000"
            placeholder="例如：轻度上呼吸道感染，生化指标正常…"
          ></textarea>
        </label>
        <label class="field field-wide" for="visit-medication">
          <span>用药与医嘱备注</span>
          <textarea
            id="visit-medication"
            v-model="medication"
            rows="2"
            maxlength="1000"
            placeholder="例如：多西环素每日一次，连服 7 天…"
          ></textarea>
        </label>
        <ScheduleFields
          prefix="visit"
          label="复诊日期"
          v-model:next-on="schedule.nextOn"
          v-model:interval-unit="schedule.intervalUnit"
          v-model:interval-count="schedule.intervalCount"
          v-model:lead-days="schedule.leadDays"
        />
      </div>
      <p v-if="error" class="field-error" role="alert" style="margin-top: 12px">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary btn-sm" type="submit" :disabled="saving">
          {{ saving ? '正在保存…' : '保存就诊' }}
        </button>
      </div>
    </form>

    <div v-if="error && !open" style="padding: 16px 24px 0">
      <p class="notice notice-error" role="alert"><span>{{ error }}</span></p>
    </div>

    <div v-if="!records.length" class="empty-state-inline">
      还没有就诊记录。
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>就诊日期</th>
            <th>症状与诊断</th>
            <th>用药备注</th>
            <th>复诊安排与完成</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="record in displayedRecords" :key="record.id">
            <td data-label="就诊日期" class="cell-date">{{ formatDate(record.visitedOn) }}</td>

            <td data-label="症状与诊断">
              <div v-if="record.symptoms" class="clinical-line">
                <span class="clinical-tag">症状</span>
                <span>{{ record.symptoms }}</span>
              </div>
              <div v-if="record.diagnosis" class="clinical-line">
                <span class="clinical-tag">诊断</span>
                <span>{{ record.diagnosis }}</span>
              </div>
              <span v-if="!record.symptoms && !record.diagnosis" class="cell-sub" style="margin-top: 0">—</span>
            </td>

            <td data-label="用药备注">
              <div v-if="record.medication" class="cell-notes">{{ record.medication }}</div>
              <span v-else class="cell-sub" style="margin-top: 0">—</span>
            </td>

            <td data-label="复诊安排与完成">
              <div v-if="record.followUpOn">
                <span class="pill pill-pine">
                  {{ scheduleSummary('复诊', record.followUpOn, record.intervalUnit, record.intervalCount, record.leadDays) }}
                </span>
              </div>
              <div v-else class="cell-sub" style="margin-top: 0">无复诊安排（不提醒）</div>

              <div v-if="record.completions.length" class="cell-completions">
                <span
                  v-for="(done, index) in record.completions"
                  :key="`${record.id}-${index}`"
                  class="pill pill-safe"
                >
                  已于 {{ formatDate(done.completedOn) }} 完成
                </span>
              </div>
            </td>

            <td>
              <div class="td-actions">
                <button class="btn btn-secondary btn-xs" type="button" @click="startEdit(record)">修改</button>
                <button class="text-button" type="button" @click="remove(record)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="hasHiddenInPreview" class="section-more-bar">
      <span class="pagination-info tabular">
        仅展示最近 {{ previewLimit }} 条，共 {{ records.length }} 条就诊记录
      </span>
      <button class="btn btn-secondary btn-xs" type="button" @click="emit('viewAll')">
        查看全部就诊记录（{{ records.length }} 条） →
      </button>
    </div>

    <div v-else-if="!isPreview && totalPages > 1" class="pagination-bar">
      <span class="pagination-info tabular">
        第 {{ page }} / {{ totalPages }} 页 · 共 {{ records.length }} 条记录
      </span>
      <div class="pagination-actions">
        <button class="btn btn-secondary btn-xs" type="button" :disabled="page <= 1" @click="page -= 1">
          上一页
        </button>
        <button
          class="btn btn-secondary btn-xs"
          type="button"
          :disabled="page >= totalPages"
          @click="page += 1"
        >
          下一页
        </button>
      </div>
    </div>
  </section>
</template>
