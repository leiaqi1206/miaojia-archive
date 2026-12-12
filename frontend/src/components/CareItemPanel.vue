<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import ScheduleFields from './ScheduleFields.vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { emptySchedule, formatDate, schedulePayload, scheduleSummary } from '../dates'
import type { DatedCare, ScheduleInput } from '../types'

const props = defineProps<{ catId: string; kind: 'vaccine' | 'deworm'; previewLimit?: number }>()
const emit = defineEmits<{ viewAll: [] }>()
const records = ref<DatedCare[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const item = ref('')
const givenOn = ref('')
const notes = ref('')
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
  () => [props.catId, props.kind, props.previewLimit],
  () => {
    page.value = 1
  },
)

watch(totalPages, (max) => {
  if (page.value > max) page.value = max
})

const copy = {
  vaccine: {
    title: '疫苗记录',
    item: '接种项目',
    date: '接种日期',
    action: '＋ 记一笔疫苗',
    path: 'vaccines',
    placeholder: '例如：猫三联第一针、狂犬疫苗',
  },
  deworm: {
    title: '驱虫记录',
    item: '项目或用药',
    date: '驱虫日期',
    action: '＋ 记一笔驱虫',
    path: 'dewormings',
    placeholder: '例如：大宠爱体外、海乐妙体内',
  },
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
  <section class="record-card-panel" :aria-labelledby="`${kind}-title`">
    <div class="record-panel-head">
      <div class="record-panel-title-wrap">
        <div class="record-panel-title-row">
          <h2 :id="`${kind}-title`">{{ copy[kind].title }}</h2>
          <span v-if="records.length" class="pill pill-neutral tabular">{{ records.length }} 条</span>
        </div>
        <p class="record-panel-desc">保存后可在当前表格中随时修改或删除；填写下一次日期后会自动进入提醒列表。</p>
      </div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">
        {{ copy[kind].action }}
      </button>
    </div>

    <form
      v-if="open"
      class="inline-drawer"
      style="margin-top: 18px"
      novalidate
      @submit.prevent="save"
    >
      <div class="inline-drawer-head">
        <h3>{{ editing ? `修改${copy[kind].title}` : `新增${copy[kind].title}` }}</h3>
        <button class="btn btn-ghost btn-xs" type="button" @click="open = false">关闭</button>
      </div>
      <div class="form-grid">
        <label class="field" :for="`${kind}-item`">
          <span>{{ copy[kind].item }} <b>*</b></span>
          <input
            :id="`${kind}-item`"
            v-model="item"
            type="text"
            maxlength="80"
            :placeholder="copy[kind].placeholder"
            required
          />
        </label>
        <label class="field" :for="`${kind}-date`">
          <span>{{ copy[kind].date }} <b>*</b></span>
          <input :id="`${kind}-date`" v-model="givenOn" type="date" required />
        </label>
        <ScheduleFields
          :prefix="kind"
          v-model:next-on="schedule.nextOn"
          v-model:interval-unit="schedule.intervalUnit"
          v-model:interval-count="schedule.intervalCount"
          v-model:lead-days="schedule.leadDays"
        />
        <label class="field field-wide" :for="`${kind}-notes`">
          <span>备注</span>
          <textarea
            :id="`${kind}-notes`"
            v-model="notes"
            rows="3"
            maxlength="1000"
            placeholder="例如：医院名称、疫苗批号、接种后精神状态…"
          ></textarea>
        </label>
      </div>
      <p v-if="error" class="field-error" role="alert" style="margin-top: 12px">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary btn-sm" type="submit" :disabled="saving">
          {{ saving ? '正在保存…' : '保存' }}
        </button>
      </div>
    </form>

    <div v-if="error && !open" style="padding: 16px 24px 0">
      <p class="notice notice-error" role="alert"><span>{{ error }}</span></p>
    </div>

    <div v-if="!records.length" class="empty-state-inline">
      还没有{{ copy[kind].title }}。
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>{{ copy[kind].item }}</th>
            <th>{{ copy[kind].date }}</th>
            <th>下一次与提醒规则</th>
            <th>备注与完成记录</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="record in displayedRecords" :key="record.id">
            <td :data-label="copy[kind].item">
              <div class="cell-primary">{{ record.item }}</div>
            </td>

            <td :data-label="copy[kind].date" class="cell-date">
              {{ formatDate(record.givenOn) }}
            </td>

            <td data-label="下一次与提醒规则">
              <template v-if="record.nextOn">
                <span class="pill pill-pine">
                  {{ scheduleSummary('下一次', record.nextOn, record.intervalUnit, record.intervalCount, record.leadDays) }}
                </span>
              </template>
              <span v-else class="cell-sub" style="margin-top: 0">无下一次安排（不提醒）</span>
            </td>

            <td data-label="备注与完成记录">
              <div v-if="record.notes" class="cell-notes">{{ record.notes }}</div>
              <div v-if="record.completions.length" class="cell-completions">
                <span
                  v-for="(done, index) in record.completions"
                  :key="`${record.id}-${index}`"
                  class="pill pill-safe"
                >
                  已于 {{ formatDate(done.completedOn) }} 完成
                </span>
              </div>
              <span v-if="!record.notes && !record.completions.length" class="cell-sub" style="margin-top: 0">—</span>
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
        仅展示最近 {{ previewLimit }} 条，共 {{ records.length }} 条{{ copy[kind].title }}
      </span>
      <button class="btn btn-secondary btn-xs" type="button" @click="emit('viewAll')">
        查看全部{{ copy[kind].title }}（{{ records.length }} 条） →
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
