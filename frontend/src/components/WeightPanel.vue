<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday } from '../dates'
import { parseCatWeight } from '../catWeight'
import type { WeightRecord } from '../types'

const props = defineProps<{ catId: string; previewLimit?: number }>()
const emit = defineEmits<{ viewAll: [] }>()
const records = ref<WeightRecord[]>([])
const error = ref('')
const open = ref(false)
const editing = ref('')
const recordedOn = ref(localToday())
const valueKg = ref('')
const saving = ref(false)
const page = ref(1)
const fullPageSize = 10

// 按时间升序排列用于趋势图计算
const chronological = computed(() =>
  [...records.value].sort((a, b) => a.recordedOn.localeCompare(b.recordedOn)),
)

const rowsWithDelta = computed(() =>
  records.value.map((record, index) => {
    const prev = records.value[index + 1]
    const delta = prev ? Number((record.valueKg - prev.valueKg).toFixed(2)) : null
    return { record, delta }
  }),
)

const isPreview = computed(
  () => typeof props.previewLimit === 'number' && props.previewLimit > 0,
)

const hasHiddenInPreview = computed(
  () => isPreview.value && rowsWithDelta.value.length > (props.previewLimit ?? 0),
)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(rowsWithDelta.value.length / fullPageSize)),
)

const displayedRows = computed(() => {
  if (isPreview.value) {
    return rowsWithDelta.value.slice(0, props.previewLimit)
  }
  const safePage = Math.min(page.value, totalPages.value)
  const start = (safePage - 1) * fullPageSize
  return rowsWithDelta.value.slice(start, start + fullPageSize)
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

const chart = computed(() => {
  const list = chronological.value
  if (list.length < 2) return null
  const width = 840
  const height = 100
  const padX = 18
  const padY = 14
  const values = list.map((item) => item.valueKg)
  const min = Math.min(...values)
  const max = Math.max(...values)
  const span = max - min || 1
  const points = list.map((item, idx) => {
    const x = padX + (idx / (list.length - 1)) * (width - padX * 2)
    const y = height - padY - ((item.valueKg - min) / span) * (height - padY * 2)
    return { x: Number(x.toFixed(1)), y: Number(y.toFixed(1)), item }
  })
  const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x},${p.y}`).join(' ')
  const areaPath = `${linePath} L${points[points.length - 1].x},${height} L${points[0].x},${height} Z`
  const latest = list[list.length - 1]
  const previous = list[list.length - 2]
  const diff = Number((latest.valueKg - previous.valueKg).toFixed(2))
  return { width, height, points, linePath, areaPath, latest, diff, min, max }
})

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
    const path = editing.value
      ? `/api/cats/${props.catId}/weights/${editing.value}`
      : `/api/cats/${props.catId}/weights`
    await api(path, {
      method: editing.value ? 'PATCH' : 'POST',
      body: { recordedOn: recordedOn.value, valueKg: String(weight) },
    })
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
  <section class="record-card-panel" aria-labelledby="weight-title">
    <div class="record-panel-head">
      <div class="record-panel-title-wrap">
        <div class="record-panel-title-row">
          <h2 id="weight-title">体重记录</h2>
          <span v-if="records.length" class="pill pill-neutral tabular">{{ records.length }} 条</span>
        </div>
        <p class="record-panel-desc">每次称重单独保存日期和公斤数。档案上的当前体重不会自动变成一条历史。</p>
      </div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">＋ 记一笔体重</button>
    </div>

    <!-- 新增 / 编辑抽屉表单 -->
    <form
      v-if="open"
      class="inline-drawer"
      style="margin-top: 18px"
      data-form="weight-check"
      novalidate
      @submit.prevent="save"
    >
      <div class="inline-drawer-head">
        <h3>{{ editing ? '修改体重记录' : '新增体重记录' }}</h3>
        <button class="btn btn-ghost btn-xs" type="button" @click="open = false">关闭</button>
      </div>
      <div class="form-grid">
        <label class="field" for="weight-date">
          <span>称重日期 <b>*</b></span>
          <input id="weight-date" v-model="recordedOn" type="date" :max="localToday()" required />
        </label>
        <label class="field" for="weight-value">
          <span>体重 (kg) <b>*</b></span>
          <div class="input-with-unit">
            <input
              id="weight-value"
              v-model="valueKg"
              type="number"
              min="0.1"
              max="15"
              step="0.1"
              inputmode="decimal"
              placeholder="例如：4.2"
              required
            />
            <span class="input-unit" aria-hidden="true">kg</span>
          </div>
        </label>
      </div>
      <p v-if="error" class="field-error" role="alert" style="margin-top: 12px">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary btn-sm" type="submit" :disabled="saving">
          {{ saving ? '正在保存…' : '保存体重' }}
        </button>
      </div>
    </form>

    <div v-if="error && !open" style="padding: 16px 24px 0">
      <p class="notice notice-error" role="alert"><span>{{ error }}</span></p>
    </div>

    <!-- 轻量 SVG 体重趋势曲线 -->
    <div v-if="chart" class="weight-chart-card" aria-label="体重历史趋势图">
      <div class="weight-chart-head">
        <div class="weight-chart-stats">
          <span class="weight-chart-latest">{{ chart.latest.valueKg }} kg</span>
          <span
            class="pill tabular"
            :class="chart.diff > 0 ? 'pill-pine' : chart.diff < 0 ? 'pill-amber' : 'pill-neutral'"
          >
            较上次 {{ chart.diff > 0 ? `+${chart.diff}` : chart.diff }} kg
          </span>
        </div>
        <span class="weight-chart-meta tabular">
          区间 {{ chart.min }} – {{ chart.max }} kg · 最近称重 {{ formatDate(chart.latest.recordedOn) }}
        </span>
      </div>
      <svg
        class="weight-svg"
        :viewBox="`0 0 ${chart.width} ${chart.height}`"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="体重走势折线图"
      >
        <defs>
          <linearGradient id="weightAreaFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#1B4332" stop-opacity="0.18" />
            <stop offset="100%" stop-color="#1B4332" stop-opacity="0.01" />
          </linearGradient>
        </defs>
        <path :d="chart.areaPath" fill="url(#weightAreaFill)" />
        <path
          :d="chart.linePath"
          fill="none"
          stroke="#1B4332"
          stroke-width="2.5"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <circle
          v-for="pt in chart.points"
          :key="pt.item.id"
          :cx="pt.x"
          :cy="pt.y"
          r="4"
          fill="#FFFFFF"
          stroke="#1B4332"
          stroke-width="2.2"
        />
      </svg>
    </div>

    <div v-if="!records.length" class="empty-state-inline">
      还没有带日期的体重记录，点击右上角「记一笔体重」开始追踪变化。
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>称重日期</th>
            <th>体重</th>
            <th>较上次变化</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in displayedRows" :key="row.record.id">
            <td data-label="称重日期" class="cell-date">{{ formatDate(row.record.recordedOn) }}</td>
            <td data-label="体重" class="cell-mono-strong">{{ row.record.valueKg }} kg</td>
            <td data-label="较上次变化">
              <span v-if="row.delta === null" class="pill pill-neutral">基准记录</span>
              <span
                v-else-if="row.delta === 0"
                class="pill pill-neutral tabular"
              >
                持平 (0.0 kg)
              </span>
              <span
                v-else
                class="pill tabular"
                :class="row.delta > 0 ? 'pill-pine' : 'pill-amber'"
              >
                {{ row.delta > 0 ? `+${row.delta}` : row.delta }} kg
              </span>
            </td>
            <td>
              <div class="td-actions">
                <button class="btn btn-secondary btn-xs" type="button" @click="startEdit(row.record)">
                  修改
                </button>
                <button class="text-button" type="button" @click="remove(row.record)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="hasHiddenInPreview" class="section-more-bar">
      <span class="pagination-info tabular">
        仅展示最近 {{ previewLimit }} 条，共 {{ records.length }} 条体重记录
      </span>
      <button class="btn btn-secondary btn-xs" type="button" @click="emit('viewAll')">
        查看全部体重记录（{{ records.length }} 条） →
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
