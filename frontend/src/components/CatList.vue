<script setup lang="ts">
import { computed, ref } from 'vue'
import BrandMark from './BrandMark.vue'
import ClaimPanel from './ClaimPanel.vue'
import { errorText } from '../api'
import { cats, refreshCats } from '../cats'
import { formatDate } from '../dates'
import {
  activeFamilyId,
  createFamily,
  deleteFamily,
  families,
  refreshFamilies,
  renameFamily,
} from '../families'
import { readLocalCats } from '../localArchives'
import { navigate, startNewCat } from '../router'
import { currentUser } from '../session'
import type { Cat, Family } from '../types'

const search = ref('')
const sortBy = ref<'updated' | 'name' | 'weight'>('updated')
const layout = ref<'grid' | 'table'>('grid')
const localCount = ref(readLocalCats().length)

// 家庭管理面板状态
const showFamilyManager = ref(false)
const newFamilyName = ref('')
const familyBusy = ref(false)
const familyError = ref('')
const familyNotice = ref('')
const renamingId = ref('')
const renamingName = ref('')

const hasMultipleFamilies = computed(() => families.value.length > 1)

const activeFamily = computed(() =>
  activeFamilyId.value === 'all' ? null : families.value.find((f) => f.id === activeFamilyId.value) ?? null,
)

function splitTraits(value: string) {
  return value
    .split(/[、,，/；;]+/)
    .map((item) => item.trim())
    .filter(Boolean)
    .slice(0, 3)
}

const familyScopedCats = computed(() => {
  if (activeFamilyId.value === 'all') return cats.value
  return cats.value.filter((cat) => cat.familyId === activeFamilyId.value)
})

const visibleCats = computed(() => {
  const query = search.value.trim().toLocaleLowerCase()
  const filtered = query
    ? familyScopedCats.value.filter((cat) =>
        `${cat.name} ${cat.breed} ${cat.personality} ${cat.familyName ?? ''}`.toLocaleLowerCase().includes(query),
      )
    : [...familyScopedCats.value]

  if (sortBy.value === 'name') {
    filtered.sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
  } else if (sortBy.value === 'weight') {
    filtered.sort((a, b) => (b.weight ?? -1) - (a.weight ?? -1))
  }
  return filtered
})

function openCat(cat: Cat) {
  navigate(`/cats/${encodeURIComponent(cat.id)}`)
}

function editCat(cat: Cat) {
  navigate(`/cats/${encodeURIComponent(cat.id)}/edit`)
}

function recount() {
  localCount.value = readLocalCats().length
  void refreshFamilies()
}

async function handleCreateFamily() {
  const name = newFamilyName.value.trim()
  if (!name) {
    familyError.value = '请填写新家庭的名称。'
    return
  }
  familyBusy.value = true
  familyError.value = ''
  familyNotice.value = ''
  try {
    const created = await createFamily(name)
    newFamilyName.value = ''
    activeFamilyId.value = created.id
    familyNotice.value = `已新建家庭「${created.name}」。`
  } catch (reason) {
    familyError.value = errorText(reason, '创建家庭失败，请稍后重试。')
  } finally {
    familyBusy.value = false
  }
}

function startRename(fam: Family) {
  renamingId.value = fam.id
  renamingName.value = fam.name
  familyError.value = ''
  familyNotice.value = ''
}

async function confirmRename(fam: Family) {
  const name = renamingName.value.trim()
  if (!name) {
    familyError.value = '家庭名称不能为空。'
    return
  }
  familyBusy.value = true
  familyError.value = ''
  try {
    await renameFamily(fam.id, name)
    await refreshCats()
    renamingId.value = ''
    familyNotice.value = `已将家庭名称修改为「${name}」。`
  } catch (reason) {
    familyError.value = errorText(reason, '重命名失败，请稍后重试。')
  } finally {
    familyBusy.value = false
  }
}

async function handleDeleteFamily(fam: Family) {
  if (!window.confirm(`确定删除家庭「${fam.name}」吗？`)) return
  familyBusy.value = true
  familyError.value = ''
  familyNotice.value = ''
  try {
    await deleteFamily(fam.id)
    familyNotice.value = `已删除家庭「${fam.name}」。`
  } catch (reason) {
    familyError.value = errorText(reason, '删除家庭失败，请稍后重试。')
  } finally {
    familyBusy.value = false
  }
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
    <p class="eyebrow">我的猫咪</p>
    <h1>请先登录账号</h1>
    <p>
      登录后才能查看这个账号里的档案。{{
        localCount ? `这台浏览器里还有 ${localCount} 份尚未认领的档案，登录后可以选择认领。` : ''
      }}
    </p>
    <div class="form-actions">
      <button class="btn btn-secondary" type="button" @click="navigate('/register')">注册账号</button>
      <button class="btn btn-primary" type="button" @click="navigate('/login')">登录</button>
    </div>
  </section>

  <template v-else>
    <ClaimPanel @changed="recount" />

    <div class="page-header">
      <div>
        <p class="eyebrow">多家庭成员名册</p>
        <h1>{{ activeFamily ? `${activeFamily.name} · 猫咪档案` : '全部猫咪档案' }}</h1>
        <p class="page-subtitle">
          {{
            familyScopedCats.length
              ? `当前视图共 ${familyScopedCats.length} 只猫咪，点击任意档案查看健康与照护记录。`
              : activeFamily
                ? `「${activeFamily.name}」里还没有猫咪，点击右上角即可添加到该家庭。`
                : '这个账号里还没有猫咪，先从名字和照片开始建立第一份档案。'
          }}
        </p>
      </div>
      <div class="header-action-group">
        <button
          class="btn btn-secondary"
          type="button"
          @click="showFamilyManager = !showFamilyManager"
        >
          {{ showFamilyManager ? '收起家庭管理' : '管理家庭' }}
        </button>
        <button class="btn btn-primary" type="button" @click="startNewCat">＋ 创建猫咪档案</button>
      </div>
    </div>

    <!-- 多家庭切换条 -->
    <div class="family-bar" role="tablist" aria-label="切换家庭视图">
      <button
        class="family-pill"
        :class="{ 'is-active': activeFamilyId === 'all' }"
        type="button"
        @click="activeFamilyId = 'all'"
      >
        <span>全部家庭</span>
        <span class="family-pill-count">{{ cats.length }}</span>
      </button>
      <button
        v-for="fam in families"
        :key="fam.id"
        class="family-pill"
        :class="{ 'is-active': activeFamilyId === fam.id }"
        type="button"
        @click="activeFamilyId = fam.id"
      >
        <span>{{ fam.name }}</span>
        <span class="family-pill-count">{{ fam.catCount }}</span>
      </button>
      <button
        class="family-pill family-pill-add"
        type="button"
        @click="showFamilyManager = true"
      >
        ＋ 新建家庭
      </button>
    </div>

    <!-- 家庭管理内联抽屉 -->
    <section v-if="showFamilyManager" class="family-manager-drawer" aria-label="家庭管理">
      <div class="inline-drawer-head">
        <h3>家庭管理（当前共 {{ families.length }} 个家庭）</h3>
        <button class="btn btn-ghost btn-xs" type="button" @click="showFamilyManager = false">收起</button>
      </div>

      <form class="family-create-row" @submit.prevent="handleCreateFamily">
        <input
          v-model="newFamilyName"
          type="text"
          maxlength="30"
          placeholder="输入新家庭名称，例如：爸妈家、工作室、寄养临时组…"
          aria-label="新家庭名称"
        />
        <button class="btn btn-primary btn-sm" type="submit" :disabled="familyBusy">
          ＋ 添加家庭
        </button>
      </form>

      <p v-if="familyError" class="field-error" role="alert" style="margin-top: 10px">{{ familyError }}</p>
      <p v-if="familyNotice" class="field-note" role="status" style="margin-top: 10px">{{ familyNotice }}</p>

      <ul class="family-manage-list">
        <li v-for="fam in families" :key="fam.id">
          <template v-if="renamingId === fam.id">
            <div class="family-rename-row">
              <input
                v-model="renamingName"
                type="text"
                maxlength="30"
                aria-label="修改家庭名称"
              />
              <button class="btn btn-primary btn-xs" type="button" :disabled="familyBusy" @click="confirmRename(fam)">
                保存
              </button>
              <button class="btn btn-secondary btn-xs" type="button" @click="renamingId = ''">取消</button>
            </div>
          </template>
          <template v-else>
            <div class="family-manage-info">
              <strong>{{ fam.name }}</strong>
              <span class="pill pill-neutral tabular">{{ fam.catCount }} 只猫咪</span>
            </div>
            <div class="family-manage-actions">
              <button class="btn btn-secondary btn-xs" type="button" @click="startRename(fam)">重命名</button>
              <button
                v-if="families.length > 1"
                class="text-button"
                type="button"
                :disabled="familyBusy"
                @click="handleDeleteFamily(fam)"
              >
                删除
              </button>
            </div>
          </template>
        </li>
      </ul>
    </section>

    <!-- 搜索、排序与视图切换工具栏 -->
    <div v-if="familyScopedCats.length" class="directory-toolbar">
      <label class="search-box">
        <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.5-3.5" stroke-linecap="round" />
        </svg>
        <input
          v-model="search"
          type="search"
          placeholder="搜索猫咪名字、品种或性格关键词…"
          aria-label="搜索猫咪名字或品种"
        />
        <button
          v-if="search"
          class="search-clear"
          type="button"
          aria-label="清空搜索"
          @click="search = ''"
        >
          ×
        </button>
      </label>

      <div class="toolbar-controls">
        <span class="record-count">显示 {{ visibleCats.length }} / {{ familyScopedCats.length }} 份</span>
        <select v-model="sortBy" class="toolbar-select" aria-label="排序方式">
          <option value="updated">默认排序</option>
          <option value="name">按名字排序</option>
          <option value="weight">按当前体重</option>
        </select>
        <div class="view-toggle" role="group" aria-label="切换展示方式">
          <button
            type="button"
            :class="{ 'is-active': layout === 'grid' }"
            @click="layout = 'grid'"
          >
            卡片
          </button>
          <button
            type="button"
            :class="{ 'is-active': layout === 'table' }"
            @click="layout = 'table'"
          >
            表格
          </button>
        </div>
      </div>
    </div>

    <!-- 卡片视图 -->
    <div v-if="familyScopedCats.length && visibleCats.length && layout === 'grid'" class="cat-grid">
      <button
        v-for="cat in visibleCats"
        :key="cat.id"
        class="cat-card"
        type="button"
        @click="openCat(cat)"
      >
        <div class="cat-card-photo">
          <img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" />
          <span v-else class="cat-placeholder" aria-hidden="true"><BrandMark /></span>
          <span v-if="hasMultipleFamilies && cat.familyName" class="cat-card-family">{{ cat.familyName }}</span>
          <span v-if="cat.gender" class="cat-card-gender">{{ cat.gender }}</span>
        </div>

        <div class="cat-card-body">
          <div class="cat-card-title-row">
            <span class="cat-card-name">{{ cat.name }}</span>
            <span v-if="cat.weight != null" class="cat-card-weight">{{ cat.weight }} kg</span>
          </div>
          <p class="cat-card-breed">
            {{ cat.breed || '品种未填写' }}
            <template v-if="cat.birthday"> · {{ formatDate(cat.birthday) }}出生</template>
          </p>

          <div v-if="cat.personality" class="cat-card-tags">
            <span v-for="trait in splitTraits(cat.personality)" :key="trait" class="tag-chip">
              {{ trait }}
            </span>
          </div>

          <div class="cat-card-foot">
            <span>{{ cat.weight == null ? '未填当前体重' : '健康档案就绪' }}</span>
            <span class="cat-card-link">查看档案 →</span>
          </div>
        </div>
      </button>

      <button class="cat-add-card" type="button" @click="startNewCat">
        <span class="cat-add-plus" aria-hidden="true">＋</span>
        <strong>添加另一只猫</strong>
        <small>{{ activeFamily ? `添加到「${activeFamily.name}」` : '继续为家庭新成员建立档案' }}</small>
      </button>
    </div>

    <!-- 现代数据表格视图 -->
    <section v-else-if="familyScopedCats.length && visibleCats.length && layout === 'table'" class="record-card-panel">
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>猫咪成员</th>
              <th v-if="hasMultipleFamilies">所属家庭</th>
              <th>品种</th>
              <th>性别</th>
              <th>出生日期</th>
              <th>当前体重</th>
              <th>性格关键词</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="cat in visibleCats" :key="cat.id">
              <td data-label="猫咪成员">
                <div class="table-cat-cell">
                  <div class="table-cat-thumb">
                    <img v-if="cat.photo" :src="cat.photo" :alt="`${cat.name}的照片`" />
                    <BrandMark v-else />
                  </div>
                  <div>
                    <div class="cell-primary">{{ cat.name }}</div>
                    <div v-if="cat.notes" class="cell-sub">{{ cat.notes.slice(0, 26) }}{{ cat.notes.length > 26 ? '…' : '' }}</div>
                  </div>
                </div>
              </td>
              <td v-if="hasMultipleFamilies" data-label="所属家庭" class="cell-nowrap">
                <span class="pill pill-pine">{{ cat.familyName || '默认家庭' }}</span>
              </td>
              <td data-label="品种" class="cell-nowrap">{{ cat.breed || '—' }}</td>
              <td data-label="性别">
                <span v-if="cat.gender" class="pill pill-neutral">{{ cat.gender }}</span>
                <span v-else class="cell-sub">未填写</span>
              </td>
              <td data-label="出生日期" class="cell-date">{{ cat.birthday ? formatDate(cat.birthday) : '—' }}</td>
              <td data-label="当前体重">
                <span v-if="cat.weight != null" class="cell-mono-strong">{{ cat.weight }} kg</span>
                <span v-else class="cell-sub">未填写</span>
              </td>
              <td data-label="性格关键词">
                <div v-if="cat.personality" class="cat-card-tags" style="margin-top: 0">
                  <span v-for="trait in splitTraits(cat.personality)" :key="trait" class="tag-chip">{{ trait }}</span>
                </div>
                <span v-else class="cell-sub">—</span>
              </td>
              <td>
                <div class="td-actions">
                  <button class="btn btn-primary btn-xs" type="button" @click="openCat(cat)">打开档案</button>
                  <button class="btn btn-secondary btn-xs" type="button" @click="editCat(cat)">编辑</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- 搜索无结果 -->
    <section v-else-if="familyScopedCats.length" class="empty-state">
      <div class="empty-illustration" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.5-3.5" stroke-linecap="round" />
        </svg>
      </div>
      <h2>没有找到匹配的猫咪</h2>
      <p>试试其他名字、品种或性格关键词，或者清空搜索条件。</p>
      <div class="form-actions">
        <button class="btn btn-secondary" type="button" @click="search = ''">清空搜索条件</button>
      </div>
    </section>

    <!-- 尚无档案 -->
    <section v-else class="empty-state">
      <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
      <p class="eyebrow">{{ activeFamily ? activeFamily.name : '第一份家庭档案' }}</p>
      <h2>{{ activeFamily ? `「${activeFamily.name}」还没有猫咪档案` : '还没有猫咪档案' }}</h2>
      <p>从名字和品种开始，慢慢补上照片、生日、体重变化和它的小习惯。</p>
      <div class="form-actions">
        <button class="btn btn-primary" type="button" @click="startNewCat">创建猫咪档案</button>
      </div>
    </section>
  </template>
</template>
