<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday } from '../dates'
import type { DietRecord } from '../types'

const props = defineProps<{ catId: string; previewLimit?: number }>()
const emit = defineEmits<{ viewAll: [] }>()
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
    const path = editing.value
      ? `/api/cats/${props.catId}/diets/${editing.value}`
      : `/api/cats/${props.catId}/diets`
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
  <section class="record-card-panel" aria-labelledby="diet-title">
    <div class="record-panel-head">
      <div class="record-panel-title-wrap">
        <div class="record-panel-title-row">
          <h2 id="diet-title">饮食记录</h2>
          <span v-if="records.length" class="pill pill-neutral tabular">{{ records.length }} 条</span>
        </div>
        <p class="record-panel-desc">记录食物、数量与单位（g / ml / 份）。饮食记录不会产生到期提醒。</p>
      </div>
      <button class="btn btn-primary btn-sm" type="button" @click="startCreate">＋ 记一笔饮食</button>
    </div>

    <form
      v-if="open"
      class="inline-drawer"
      style="margin-top: 18px"
      novalidate
      @submit.prevent="save"
    >
      <div class="inline-drawer-head">
        <h3>{{ editing ? '修改饮食记录' : '新增饮食记录' }}</h3>
        <button class="btn btn-ghost btn-xs" type="button" @click="open = false">关闭</button>
      </div>
      <div class="form-grid">
        <label class="field" for="diet-date">
          <span>日期 <b>*</b></span>
          <input id="diet-date" v-model="recordedOn" type="date" :max="localToday()" required />
        </label>
        <label class="field" for="diet-food">
          <span>食物名称 <b>*</b></span>
          <input
            id="diet-food"
            v-model="food"
            type="text"
            maxlength="80"
            placeholder="例如：主食鸡肉罐头、冻干鸡胸"
            required
          />
        </label>
        <label class="field" for="diet-amount">
          <span>数量 <b>*</b></span>
          <input
            id="diet-amount"
            v-model="amount"
            type="number"
            min="0.01"
            step="0.01"
            inputmode="decimal"
            placeholder="例如：85"
            required
          />
        </label>
        <label class="field" for="diet-unit">
          <span>单位 <b>*</b></span>
          <select id="diet-unit" v-model="unit">
            <option value="g">g</option>
            <option value="ml">ml</option>
            <option value="份">份</option>
          </select>
        </label>
        <label class="field field-wide" for="diet-notes">
          <span>备注</span>
          <textarea
            id="diet-notes"
            v-model="notes"
            rows="2"
            maxlength="1000"
            placeholder="例如：适口性很好、加了温水拌匀…"
          ></textarea>
        </label>
      </div>
      <p v-if="error" class="field-error" role="alert" style="margin-top: 12px">{{ error }}</p>
      <div class="form-actions">
        <button class="btn btn-secondary btn-sm" type="button" @click="open = false">取消</button>
        <button class="btn btn-primary btn-sm" type="submit" :disabled="saving">
          {{ saving ? '正在保存…' : '保存饮食' }}
        </button>
      </div>
    </form>

    <div v-if="error && !open" style="padding: 16px 24px 0">
      <p class="notice notice-error" role="alert"><span>{{ error }}</span></p>
    </div>

    <div v-if="!records.length" class="empty-state-inline">
      还没有饮食记录。
    </div>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>日期</th>
            <th>食物</th>
            <th>分量</th>
            <th>备注</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="record in displayedRecords" :key="record.id">
            <td data-label="日期" class="cell-date">{{ formatDate(record.recordedOn) }}</td>
            <td data-label="食物" class="cell-primary">{{ record.food }}</td>
            <td data-label="分量">
              <span class="pill pill-pine tabular">{{ record.amount }} {{ record.unit }}</span>
            </td>
            <td data-label="备注">
              <div v-if="record.notes" class="cell-notes">{{ record.notes }}</div>
              <span v-else class="cell-sub" style="margin-top: 0">—</span>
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
        仅展示最近 {{ previewLimit }} 条，共 {{ records.length }} 条饮食记录
      </span>
      <button class="btn btn-secondary btn-xs" type="button" @click="emit('viewAll')">
        查看全部饮食记录（{{ records.length }} 条） →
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
