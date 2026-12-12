<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import BrandMark from './BrandMark.vue'
import DietPanel from './DietPanel.vue'
import DewormPanel from './DewormPanel.vue'
import ReminderList from './ReminderList.vue'
import VaccinePanel from './VaccinePanel.vue'
import VisitPanel from './VisitPanel.vue'
import WeightPanel from './WeightPanel.vue'
import { api, errorText } from '../api'
import { archiveNotice, cats, refreshCats } from '../cats'
import { formatDate } from '../dates'
import { activeFamilyId, families, refreshFamilies } from '../families'
import { navigate, startNewCat } from '../router'
import { currentUser } from '../session'
import type { Cat } from '../types'

type CareTab = 'all' | 'reminder' | 'weight' | 'vaccine' | 'deworm' | 'visit' | 'diet'

const props = defineProps<{ catId: string }>()
const cat = ref<Cat | null>(null)
const missing = ref(false)
const error = ref('')
const activeTab = ref<CareTab>('all')

const tabs: { id: CareTab; label: string }[] = [
  { id: 'all', label: '全部记录' },
  { id: 'reminder', label: '即将到期' },
  { id: 'weight', label: '体重趋势' },
  { id: 'vaccine', label: '疫苗' },
  { id: 'deworm', label: '驱虫' },
  { id: 'visit', label: '就诊' },
  { id: 'diet', label: '饮食' },
]

// 跟随当前视图范围：选择「全部猫咪」时展示全部猫咪；选择了具体家庭时仅展示该家庭内的猫咪
const isAllScope = computed(() => activeFamilyId.value === 'all')
const hasMultipleFamilies = computed(() => families.value.length > 1)

const switcherCats = computed<Cat[]>(() => {
  const current = cat.value
  if (!current) return []
  const members = isAllScope.value
    ? [...cats.value]
    : cats.value.filter((item) => item.familyId === current.familyId)
  if (!members.some((item) => item.id === current.id)) {
    return [current, ...members]
  }
  return members
})

const currentSiblingIndex = computed(() =>
  switcherCats.value.findIndex((item) => item.id === cat.value?.id),
)

// 当前切换列表中存在重名猫咪时，补充家庭名或品种以便区分
const duplicateSwitcherNames = computed(() => {
  const counts = new Map<string, number>()
  for (const item of switcherCats.value) {
    const key = item.name.trim().toLocaleLowerCase()
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }
  return counts
})

function switchToCat(target: Cat) {
  if (!target || target.id === cat.value?.id) return
  navigate(`/cats/${encodeURIComponent(target.id)}`)
}

function stepSibling(delta: -1 | 1) {
  const list = switcherCats.value
  if (list.length <= 1) return
  const index = currentSiblingIndex.value < 0 ? 0 : currentSiblingIndex.value
  const nextIndex = (index + delta + list.length) % list.length
  switchToCat(list[nextIndex])
}

function setScopeAll() {
  activeFamilyId.value = 'all'
}

function setScopeCurrentFamily() {
  if (cat.value?.familyId) {
    activeFamilyId.value = cat.value.familyId
  }
}

function backToAllCats() {
  activeFamilyId.value = 'all'
  navigate('/cats')
}

function addCatInCurrentScope() {
  if (!isAllScope.value && cat.value?.familyId) {
    activeFamilyId.value = cat.value.familyId
  }
  startNewCat()
}

function siblingSubLabel(member: Cat): string {
  const key = member.name.trim().toLocaleLowerCase()
  if ((duplicateSwitcherNames.value.get(key) ?? 0) > 1) {
    if (isAllScope.value && member.familyName) return member.familyName
    return member.breed || member.gender || ''
  }
  return ''
}

function openCareTab(tab: CareTab) {
  activeTab.value = tab
  document.getElementById('care-nav-bar')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

const traits = computed(() => {
  if (!cat.value?.personality) return []
  return cat.value.personality
    .split(/[、,，/；;]+/)
    .map((item) => item.trim())
    .filter(Boolean)
})

async function load() {
  if (!currentUser.value) return
  try {
    const loaded = await api<Cat>(`/api/cats/${props.catId}`)
    cat.value = loaded
    // 若用户从外部（如首页提醒）直接跳入另一家庭的猫咪，且当前不是「全部猫咪」模式，自动对齐到该猫所属家庭
    if (activeFamilyId.value !== 'all' && loaded.familyId && activeFamilyId.value !== loaded.familyId) {
      activeFamilyId.value = loaded.familyId
    }
    missing.value = false
    error.value = ''
  } catch (reason) {
    cat.value = null
    missing.value = true
    error.value = errorText(reason, '找不到这份档案。')
  }
}

watch(
  () => [props.catId, currentUser.value?.id],
  ([nextId, nextUser], previous) => {
    const [prevId, prevUser] = previous ?? []
    if (nextUser !== prevUser || !prevId) {
      activeTab.value = 'all'
    }
    if (nextId) {
      void load()
    }
  },
  { immediate: true },
)

async function removeCat() {
  if (!cat.value || !window.confirm(`确定删除「${cat.value.name}」的档案吗？删除后无法恢复。`)) return
  try {
    await api(`/api/cats/${props.catId}`, { method: 'DELETE' })
    await Promise.all([refreshFamilies(), refreshCats()])
    navigate('/cats')
  } catch (reason) {
    error.value = errorText(reason, '删除没有保存成功，请稍后重试。')
  }
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
    <h1>请先登录</h1>
    <p>退出之后不能继续查看猫咪档案。</p>
    <div class="form-actions">
      <button class="btn btn-primary" type="button" @click="navigate('/login')">登录账号</button>
    </div>
  </section>

  <template v-else-if="cat">
    <div class="detail-top-row">
      <button class="back-link" type="button" @click="navigate('/cats')">← 返回猫咪列表</button>
    </div>

    <!-- 快捷切换猫咪栏：选中「全部猫咪」时展示全部猫咪，选中具体家庭时仅展示该家庭的猫咪 -->
    <nav class="cat-switcher-bar" aria-label="快捷切换猫咪">
      <div class="cat-switcher-meta">
        <div v-if="hasMultipleFamilies" class="scope-switch" role="group" aria-label="切换范围">
          <button
            class="scope-switch-btn"
            :class="{ 'is-active': isAllScope }"
            type="button"
            @click="setScopeAll"
          >
            全部猫咪
          </button>
          <button
            class="scope-switch-btn"
            :class="{ 'is-active': !isAllScope }"
            type="button"
            @click="setScopeCurrentFamily"
          >
            {{ cat.familyName || '当前家庭' }}
          </button>
        </div>
        <span v-else class="cat-switcher-family">{{ cat.familyName || '当前家庭' }}</span>
        <span class="cat-switcher-count">{{ switcherCats.length }} 只猫咪</span>
      </div>

      <div class="cat-switch-pills">
        <button
          v-for="member in switcherCats"
          :key="member.id"
          class="cat-switch-pill"
          :class="{ 'is-active': member.id === cat.id }"
          type="button"
          :aria-current="member.id === cat.id ? 'page' : undefined"
          :title="`${member.name}${member.familyName ? ` · ${member.familyName}` : ''}${member.breed ? ` · ${member.breed}` : ''}`"
          @click="switchToCat(member)"
        >
          <span class="cat-switch-avatar" aria-hidden="true">
            <img v-if="member.photo" :src="member.photo" alt="" />
            <span v-else>{{ member.name.slice(0, 1) }}</span>
          </span>
          <span class="cat-switch-name">{{ member.name }}</span>
          <span v-if="siblingSubLabel(member)" class="cat-switch-sub">
            {{ siblingSubLabel(member) }}
          </span>
        </button>

        <button
          v-if="switcherCats.length === 1"
          class="cat-switch-pill cat-switch-add"
          type="button"
          @click="addCatInCurrentScope"
        >
          ＋ 添加同家庭猫咪
        </button>
      </div>

      <div v-if="switcherCats.length > 1" class="cat-switcher-steppers">
        <button
          class="btn btn-secondary btn-xs"
          type="button"
          :aria-label="isAllScope ? '切换到全部猫咪中的上一只' : '切换到本家庭上一只猫咪'"
          title="上一只"
          @click="stepSibling(-1)"
        >
          ← 上一只
        </button>
        <button
          class="btn btn-secondary btn-xs"
          type="button"
          :aria-label="isAllScope ? '切换到全部猫咪中的下一只' : '切换到本家庭下一只猫咪'"
          title="下一只"
          @click="stepSibling(1)"
        >
          下一只 →
        </button>
      </div>
    </nav>

    <div v-if="error" class="notice notice-error" role="alert">
      <span>{{ error }}</span>
      <button type="button" aria-label="关闭提示" @click="error = ''">×</button>
    </div>
    <div v-if="archiveNotice" class="notice notice-success" role="status">
      <span>{{ archiveNotice }}</span>
      <button type="button" aria-label="关闭提示" @click="archiveNotice = ''">×</button>
    </div>

    <!-- 猫咪健康档案总览卡 -->
    <section class="dossier-card" aria-label="猫咪基本档案">
      <div class="dossier-photo">
        <img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" />
        <BrandMark v-else class="dossier-placeholder-icon" />
      </div>

      <div class="dossier-content">
        <div class="dossier-top">
          <div>
            <p class="eyebrow">喵家档案 · 成员健康卡</p>
            <div class="dossier-name-row">
              <h1>{{ cat.name }}</h1>
              <span v-if="cat.familyName" class="pill pill-neutral">{{ cat.familyName }}</span>
              <span v-if="cat.gender" class="pill pill-pine">{{ cat.gender }}</span>
            </div>
            <p class="dossier-breed">
              {{ cat.breed || '品种未填写' }}
              <template v-if="cat.birthday"> · {{ formatDate(cat.birthday) }}出生</template>
            </p>
          </div>
        </div>

        <dl class="dossier-metrics">
          <div class="metric-cell">
            <dt>出生日期</dt>
            <dd>{{ formatDate(cat.birthday) }}</dd>
          </div>
          <div class="metric-cell">
            <dt>性别</dt>
            <dd>{{ cat.gender || '还没有填写' }}</dd>
          </div>
          <div class="metric-cell">
            <dt>当前体重</dt>
            <dd>{{ cat.weight == null ? '还没有填写' : `${cat.weight} kg` }}</dd>
          </div>
        </dl>

        <div class="dossier-traits">
          <span class="dossier-traits-label">性格关键词</span>
          <template v-if="traits.length">
            <span v-for="trait in traits" :key="trait" class="tag-chip">{{ trait }}</span>
          </template>
          <span v-else class="cell-sub" style="margin-top: 0">还没有填写</span>
        </div>

        <div class="dossier-notes-box">
          <strong>想记下的话</strong>
          <p>{{ cat.notes || '还没有留下备注。之后可以在编辑档案时补充。' }}</p>
        </div>

        <p class="dossier-hint">提示：档案上的「当前体重」不含单独称重日期；带日期的称重历史请记在下方「体重记录」表格里。</p>

        <div class="dossier-actions">
          <button
            class="btn btn-primary btn-sm"
            type="button"
            @click="navigate(`/cats/${encodeURIComponent(cat.id)}/edit`)"
          >
            编辑档案
          </button>
          <button class="btn btn-secondary btn-sm" type="button" @click="backToAllCats">
            返回全部猫咪
          </button>
          <button class="btn btn-danger-soft btn-sm dossier-delete" type="button" @click="removeCat">
            删除档案
          </button>
        </div>
      </div>
    </section>

    <!-- 照护记录工作台筛选栏 -->
    <nav id="care-nav-bar" class="care-nav-bar" aria-label="照护记录分类切换">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        class="care-tab"
        :class="{ 'is-active': activeTab === tab.id }"
        type="button"
        @click="activeTab = tab.id"
      >
        {{ tab.label }}
      </button>
    </nav>

    <div class="care-stack">
      <ReminderList v-if="activeTab === 'all' || activeTab === 'reminder'" :cat-id="cat.id" />
      <WeightPanel
        v-if="activeTab === 'all' || activeTab === 'weight'"
        :cat-id="cat.id"
        :preview-limit="activeTab === 'all' ? 3 : undefined"
        @view-all="openCareTab('weight')"
      />
      <VaccinePanel
        v-if="activeTab === 'all' || activeTab === 'vaccine'"
        :cat-id="cat.id"
        :preview-limit="activeTab === 'all' ? 3 : undefined"
        @view-all="openCareTab('vaccine')"
      />
      <DewormPanel
        v-if="activeTab === 'all' || activeTab === 'deworm'"
        :cat-id="cat.id"
        :preview-limit="activeTab === 'all' ? 3 : undefined"
        @view-all="openCareTab('deworm')"
      />
      <VisitPanel
        v-if="activeTab === 'all' || activeTab === 'visit'"
        :cat-id="cat.id"
        :preview-limit="activeTab === 'all' ? 3 : undefined"
        @view-all="openCareTab('visit')"
      />
      <DietPanel
        v-if="activeTab === 'all' || activeTab === 'diet'"
        :cat-id="cat.id"
        :preview-limit="activeTab === 'all' ? 3 : undefined"
        @view-all="openCareTab('diet')"
      />
    </div>
  </template>

  <section v-else-if="missing" class="empty-state">
    <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
    <h2>找不到这份档案</h2>
    <p>{{ error || '它可能已经被删除，或属于别的账号。' }}</p>
    <div class="form-actions">
      <button class="btn btn-primary" type="button" @click="navigate('/cats')">返回猫咪列表</button>
    </div>
  </section>
</template>
