<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, errorText } from '../api'
import { careRevision, touchCare } from '../careRevision'
import { formatDate, localToday, scheduleSummary } from '../dates'
import { families } from '../families'
import { navigate } from '../router'
import { currentUser } from '../session'
import type { Reminder } from '../types'

type CategoryFilter = 'all' | 'vaccine' | 'deworm' | 'visit'
type StatusFilter = 'all' | 'overdue' | 'upcoming'

const props = defineProps<{ catId?: string }>()
const reminders = ref<Reminder[]>([])
const loaded = ref(false)
const loadError = ref('')
const formError = ref('')
const doneNote = ref('')
const completingId = ref('')
const completedOn = ref(localToday())
const saving = ref(false)

// 提醒分类、状态筛选与分页（避免提醒数量多时无限纵向堆叠）
const categoryFilter = ref<CategoryFilter>('all')
const statusFilter = ref<StatusFilter>('all')
const familyFilter = ref<string>('all')
const page = ref(1)
const pageSize = computed(() => (props.catId ? 4 : 5))

let loadedFor = ''
const kindPath = { vaccine: 'vaccines', deworm: 'dewormings', visit: 'visits' } as const
const kindLabel = { vaccine: '疫苗', deworm: '驱虫', visit: '复诊' } as const
const kindPillClass = { vaccine: 'pill-pine', deworm: 'pill-amber', visit: 'pill-neutral' } as const

const hasMultipleFamilies = computed(() => !props.catId && families.value.length > 1)

const familyFiltered = computed(() => {
  if (props.catId || familyFilter.value === 'all') return reminders.value
  return reminders.value.filter((item) => item.familyId === familyFilter.value)
})

const categoryCounts = computed(() => {
  const list = familyFiltered.value
  return {
    all: list.length,
    vaccine: list.filter((r) => r.sourceKind === 'vaccine').length,
    deworm: list.filter((r) => r.sourceKind === 'deworm').length,
    visit: list.filter((r) => r.sourceKind === 'visit').length,
  }
})

const categoryScoped = computed(() => {
  if (categoryFilter.value === 'all') return familyFiltered.value
  return familyFiltered.value.filter((item) => item.sourceKind === categoryFilter.value)
})

const overdueCount = computed(() => categoryScoped.value.filter((item) => item.status === 'overdue').length)
const upcomingCount = computed(() => categoryScoped.value.filter((item) => item.status === 'upcoming').length)

const filteredReminders = computed(() => {
  if (statusFilter.value === 'all') return categoryScoped.value
  return categoryScoped.value.filter((item) => item.status === statusFilter.value)
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredReminders.value.length / pageSize.value)))

const pagedReminders = computed(() => {
  const safePage = Math.min(page.value, totalPages.value)
  const start = (safePage - 1) * pageSize.value
  return filteredReminders.value.slice(start, start + pageSize.value)
})

watch([categoryFilter, statusFilter, familyFilter], () => {
  page.value = 1
})

watch(totalPages, (max) => {
  if (page.value > max) page.value = max
})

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

watch(
  () => [props.catId, careRevision.value, currentUser.value?.id],
  () => {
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
      categoryFilter.value = 'all'
      statusFilter.value = 'all'
      familyFilter.value = 'all'
      page.value = 1
      loadedFor = currentUser.value.id
    }
    void load()
  },
  { immediate: true },
)

function openComplete(reminder: Reminder) {
  completingId.value = reminder.id
  completedOn.value = localToday()
  formError.value = ''
  doneNote.value = ''
}

function closeComplete() {
  completingId.value = ''
  formError.value = ''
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
    const updated = await api<{
      nextOn?: string | null
      followUpOn?: string | null
      intervalUnit: string | null
      intervalCount: number | null
      leadDays: number
    }>(`/api/cats/${reminder.catId}/${kindPath[reminder.sourceKind]}/${reminder.sourceId}/complete`, {
      method: 'POST',
      body: { completedOn: completedOn.value },
    })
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
  <section class="record-card-panel" aria-labelledby="reminder-title">
    <div class="record-panel-head">
      <div class="record-panel-title-wrap">
        <div class="record-panel-title-row">
          <h2 id="reminder-title">即将到期提醒</h2>
          <span v-if="overdueCount" class="pill pill-overdue">
            <span class="pill-dot"></span>已逾期 {{ overdueCount }}
          </span>
          <span v-if="upcomingCount" class="pill pill-upcoming">
            <span class="pill-dot"></span>即将到期 {{ upcomingCount }}
          </span>
          <span v-if="loaded && !reminders.length && !loadError" class="pill pill-safe">全部按时</span>
        </div>
        <p class="record-panel-desc">按疫苗、驱虫、复诊分类展示已到提醒窗口或已逾期的事项，并自动分页收纳。</p>
      </div>

      <select
        v-if="hasMultipleFamilies"
        v-model="familyFilter"
        class="toolbar-select"
        aria-label="按家庭筛选提醒"
      >
        <option value="all">全部家庭</option>
        <option v-for="fam in families" :key="fam.id" :value="fam.id">
          {{ fam.name }}
        </option>
      </select>
    </div>

    <!-- 分类标签栏 + 状态筛选 -->
    <div v-if="loaded && reminders.length" class="reminder-controls">
      <div class="reminder-cat-tabs" role="tablist" aria-label="按提醒类型分类">
        <button
          class="reminder-cat-tab"
          :class="{ 'is-active': categoryFilter === 'all' }"
          type="button"
          @click="categoryFilter = 'all'"
        >
          <span>全部</span>
          <span class="tab-count">{{ categoryCounts.all }}</span>
        </button>
        <button
          class="reminder-cat-tab"
          :class="{ 'is-active': categoryFilter === 'vaccine' }"
          type="button"
          @click="categoryFilter = 'vaccine'"
        >
          <span>疫苗</span>
          <span class="tab-count">{{ categoryCounts.vaccine }}</span>
        </button>
        <button
          class="reminder-cat-tab"
          :class="{ 'is-active': categoryFilter === 'deworm' }"
          type="button"
          @click="categoryFilter = 'deworm'"
        >
          <span>驱虫</span>
          <span class="tab-count">{{ categoryCounts.deworm }}</span>
        </button>
        <button
          class="reminder-cat-tab"
          :class="{ 'is-active': categoryFilter === 'visit' }"
          type="button"
          @click="categoryFilter = 'visit'"
        >
          <span>复诊</span>
          <span class="tab-count">{{ categoryCounts.visit }}</span>
        </button>
      </div>

      <div class="reminder-status-filters" role="group" aria-label="按状态筛选">
        <button
          class="status-chip-btn"
          :class="{ 'is-active': statusFilter === 'all' }"
          type="button"
          @click="statusFilter = 'all'"
        >
          全部状态
        </button>
        <button
          class="status-chip-btn"
          :class="{ 'is-active': statusFilter === 'overdue' }"
          type="button"
          @click="statusFilter = 'overdue'"
        >
          已逾期 ({{ overdueCount }})
        </button>
        <button
          class="status-chip-btn"
          :class="{ 'is-active': statusFilter === 'upcoming' }"
          type="button"
          @click="statusFilter = 'upcoming'"
        >
          即将到期 ({{ upcomingCount }})
        </button>
      </div>
    </div>

    <div v-if="doneNote || loadError" style="padding: 16px 24px 0">
      <div v-if="doneNote" class="notice notice-success" role="status">
        <span>{{ doneNote }}</span>
        <button type="button" aria-label="关闭提示" @click="doneNote = ''">×</button>
      </div>
      <div v-if="loadError" class="notice notice-error" role="alert">
        <span>{{ loadError }}</span>
      </div>
    </div>

    <div v-if="!loaded && !loadError" class="empty-state-inline">正在读取提醒…</div>
    <div v-else-if="!reminders.length && !loadError" class="empty-state-inline">
      最近没有快到期或已逾期的事项，当前照护安排都很从容。
    </div>
    <div v-else-if="!filteredReminders.length && !loadError" class="empty-state-inline">
      当前分类或状态下没有待处理提醒。
    </div>

    <template v-else-if="pagedReminders.length">
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>状态</th>
              <th>分类</th>
              <th>提醒事项</th>
              <th v-if="!props.catId">猫咪成员</th>
              <th>到期与提前天数</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="reminder in pagedReminders" :key="reminder.id">
              <tr :class="{ 'is-row-highlight': reminder.status === 'overdue' }">
                <td data-label="状态">
                  <span
                    class="pill"
                    :class="reminder.status === 'overdue' ? 'pill-overdue' : 'pill-upcoming'"
                  >
                    <span class="pill-dot"></span>
                    {{ reminder.status === 'overdue' ? '已逾期' : '即将到期' }}
                  </span>
                </td>

                <td data-label="分类">
                  <span class="pill" :class="kindPillClass[reminder.sourceKind]">
                    {{ kindLabel[reminder.sourceKind] }}
                  </span>
                </td>

                <td data-label="提醒事项">
                  <div class="cell-primary">{{ reminder.title }}</div>
                </td>

                <td v-if="!props.catId" data-label="猫咪成员">
                  <div class="cell-primary">
                    {{ reminder.catName }}
                    <span
                      v-if="hasMultipleFamilies && reminder.familyName"
                      class="pill pill-neutral"
                      style="margin-left: 6px; padding: 1px 7px; font-size: 11px"
                    >
                      {{ reminder.familyName }}
                    </span>
                  </div>
                  <div class="cell-sub">
                    {{ reminder.catBirthday ? `${formatDate(reminder.catBirthday)}出生` : '生日未填写' }}
                  </div>
                </td>

                <td data-label="到期与提前天数">
                  <div class="cell-date">{{ formatDate(reminder.nextOn) }}</div>
                  <div class="cell-sub">提前 {{ reminder.leadDays }} 天提醒</div>
                </td>

                <td>
                  <div class="td-actions">
                    <button
                      v-if="!props.catId"
                      class="btn btn-secondary btn-xs"
                      type="button"
                      @click="navigate(`/cats/${encodeURIComponent(reminder.catId)}`)"
                    >
                      查看这只猫
                    </button>
                    <button
                      class="btn btn-primary btn-xs"
                      type="button"
                      @click="openComplete(reminder)"
                    >
                      标记完成
                    </button>
                  </div>
                </td>
              </tr>

              <tr v-if="completingId === reminder.id" class="complete-row">
                <td :colspan="props.catId ? 5 : 6">
                  <form class="complete-inline-form" novalidate @submit.prevent="complete(reminder)">
                    <label :for="`done-${reminder.id}`">
                      <span>实际完成日期</span>
                      <input
                        :id="`done-${reminder.id}`"
                        v-model="completedOn"
                        type="date"
                        :max="localToday()"
                        required
                      />
                    </label>
                    <button class="btn btn-primary btn-xs" type="submit" :disabled="saving">
                      {{ saving ? '正在保存…' : '确认完成' }}
                    </button>
                    <button class="btn btn-secondary btn-xs" type="button" @click="closeComplete">
                      取消
                    </button>
                    <p v-if="formError" class="field-error" role="alert" style="margin-left: 6px">
                      {{ formError }}
                    </p>
                  </form>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- 分页栏（超出单页容量时显示，彻底防止无限纵向堆叠） -->
      <div v-if="totalPages > 1" class="pagination-bar">
        <span class="pagination-info tabular">
          共 {{ filteredReminders.length }} 条 · 第 {{ page }} / {{ totalPages }} 页
        </span>
        <div class="pagination-actions">
          <button
            class="btn btn-secondary btn-xs"
            type="button"
            :disabled="page <= 1"
            @click="page -= 1"
          >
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
    </template>
  </section>
</template>
