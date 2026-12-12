<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import BrandMark from './BrandMark.vue'
import PhotoCropModal from './PhotoCropModal.vue'
import { api, ApiError, errorText } from '../api'
import {
  acknowledgeDuplicateName,
  decideArchiveSave,
  isDuplicateNameAcknowledged,
  matchingFamilyNameIds,
} from '../archiveSave'
import { COMMON_CAT_BREEDS, CUSTOM_BREED_VALUE, isPresetBreed } from '../breeds'
import { archiveNotice, cats, refreshCats } from '../cats'
import { parseCatWeight } from '../catWeight'
import { localToday } from '../dates'
import { activeFamilyId, families, refreshFamilies } from '../families'
import { editingId, navigate } from '../router'
import { currentUser } from '../session'
import type { Cat } from '../types'

type CatForm = {
  familyId: string
  name: string
  photo: string
  breed: string
  birthday: string
  gender: string
  weight: string
  personality: string
  notes: string
}

function defaultFamilyId(): string {
  if (activeFamilyId.value !== 'all' && families.value.some((f) => f.id === activeFamilyId.value)) {
    return activeFamilyId.value
  }
  return families.value[0]?.id ?? ''
}

const emptyForm = (): CatForm => ({
  familyId: defaultFamilyId(),
  name: '',
  photo: '',
  breed: '',
  birthday: '',
  gender: '',
  weight: '',
  personality: '',
  notes: '',
})

const form = ref<CatForm>(emptyForm())
const breedSelect = ref('')
const customBreed = ref('')

const nameError = ref('')
const weightError = ref('')
const photoError = ref('')
const storageError = ref('')
const isSaving = ref(false)
const isReadingPhoto = ref(false)
const photoInputRef = ref<HTMLInputElement | null>(null)
const pendingCropSrc = ref('')
const originalPhotoSrc = ref('')
const loadedId = ref('')
const missing = ref(false)

// 同家庭重名提醒状态：用户点击「坚持使用」后写入持久化确认，之后同一家庭+同一名字不再提醒
const ackVersion = ref(0)
const dupPromptHighlighted = ref(false)

function syncBreedInputs(breed: string) {
  const trimmed = breed.trim()
  if (!trimmed) {
    breedSelect.value = ''
    customBreed.value = ''
  } else if (isPresetBreed(trimmed)) {
    breedSelect.value = trimmed
    customBreed.value = ''
  } else {
    breedSelect.value = CUSTOM_BREED_VALUE
    customBreed.value = trimmed
  }
}

function onBreedSelectChange() {
  if (breedSelect.value === CUSTOM_BREED_VALUE) {
    form.value.breed = customBreed.value.trim()
    void nextTick(() => document.getElementById('cat-breed-custom')?.focus())
  } else {
    customBreed.value = ''
    form.value.breed = breedSelect.value
  }
}

function onCustomBreedInput() {
  form.value.breed = customBreed.value
}

function toForm(cat: Cat): CatForm {
  return {
    familyId: cat.familyId || defaultFamilyId(),
    name: cat.name,
    photo: cat.photo,
    breed: cat.breed,
    birthday: cat.birthday,
    gender: cat.gender,
    weight: cat.weight == null ? '' : String(cat.weight),
    personality: cat.personality,
    notes: cat.notes,
  }
}

watch(families, (list) => {
  if (!form.value.familyId && list.length > 0) {
    form.value.familyId = defaultFamilyId()
  }
})

let formLoad = 0

watch(
  editingId,
  async (id) => {
    const load = ++formLoad
    nameError.value = ''
    weightError.value = ''
    photoError.value = ''
    storageError.value = ''
    missing.value = false
    dupPromptHighlighted.value = false
    originalPhotoSrc.value = ''
    pendingCropSrc.value = ''
    if (!id) {
      loadedId.value = ''
      form.value = emptyForm()
      syncBreedInputs('')
      return
    }
    try {
      const loaded = await api<Cat>(`/api/cats/${id}`)
      if (load !== formLoad) return
      form.value = toForm(loaded)
      syncBreedInputs(loaded.breed)
      loadedId.value = id
    } catch (error) {
      if (load !== formLoad) return
      loadedId.value = ''
      if (error instanceof ApiError && error.status === 404) missing.value = true
      else storageError.value = errorText(error, '原来的档案读取失败，没有另存为一份新档案。')
    }
  },
  { immediate: true },
)

const selectedFamilyName = computed(() => {
  const fam = families.value.find((f) => f.id === form.value.familyId)
  return fam?.name ?? '当前家庭'
})

// 同家庭重名检测（排除当前正在编辑的这只猫；若用户已明确坚持使用则不再提醒）
const shouldWarnDuplicateName = computed(() => {
  // 依赖 ackVersion 以便确认后立即隐藏提醒
  void ackVersion.value
  const userId = currentUser.value?.id ?? ''
  const familyId = form.value.familyId || defaultFamilyId()
  const name = form.value.name.trim()
  if (!userId || !familyId || !name) return false
  const matches = matchingFamilyNameIds(name, familyId, cats.value, editingId.value)
  if (matches.length === 0) return false
  return !isDuplicateNameAcknowledged(userId, familyId, name)
})

watch(
  () => [form.value.name, form.value.familyId],
  () => {
    dupPromptHighlighted.value = false
  },
)

function insistOnDuplicateName() {
  const userId = currentUser.value?.id ?? ''
  const familyId = form.value.familyId || defaultFamilyId()
  const name = form.value.name.trim()
  if (!userId || !familyId || !name) return
  acknowledgeDuplicateName(userId, familyId, name)
  dupPromptHighlighted.value = false
  ackVersion.value += 1
}

function insistAndSave() {
  insistOnDuplicateName()
  void saveCat()
}

function openPhotoPicker() {
  if (isReadingPhoto.value) return
  photoInputRef.value?.click()
}

function clearPhoto() {
  form.value.photo = ''
  originalPhotoSrc.value = ''
  pendingCropSrc.value = ''
  photoError.value = ''
  if (photoInputRef.value) photoInputRef.value.value = ''
}

function reopenCropper() {
  const src = originalPhotoSrc.value || form.value.photo
  if (!src) return
  photoError.value = ''
  pendingCropSrc.value = src
}

function cancelCrop() {
  pendingCropSrc.value = ''
}

function applyCroppedPhoto(croppedDataUrl: string) {
  form.value.photo = croppedDataUrl
  pendingCropSrc.value = ''
  photoError.value = ''
}

function isValidImage(file: File) {
  return (
    file.type === 'image/jpeg' ||
    file.type === 'image/png' ||
    file.type === 'image/webp' ||
    file.type === 'image/gif'
  )
}

function readPhoto(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  // 立即重置 input.value，支持用户重复选择同一文件且不影响当前滚动位置
  input.value = ''
  photoError.value = ''
  if (!file) return
  if (!isValidImage(file)) {
    photoError.value = '请选择 JPG、PNG、WebP 或 GIF 图片。'
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    photoError.value = '图片请小于 8 MB。'
    return
  }
  isReadingPhoto.value = true
  const reader = new FileReader()
  reader.onload = () => {
    const rawDataUrl = String(reader.result || '')
    isReadingPhoto.value = false
    if (!rawDataUrl) {
      photoError.value = '图片读取失败，请换一张试试。'
      return
    }
    originalPhotoSrc.value = rawDataUrl
    pendingCropSrc.value = rawDataUrl
  }
  reader.onerror = () => {
    photoError.value = '图片读取失败，请换一张试试。'
    isReadingPhoto.value = false
  }
  reader.readAsDataURL(file)
}

async function saveCat() {
  const roster = loadedId.value ? [{ id: loadedId.value }, ...cats.value] : cats.value
  const decision = decideArchiveSave(editingId.value, isSaving.value, roster)
  if (decision.action === 'ignore-in-flight') {
    storageError.value = '这份档案正在保存，请不要重复提交。'
    return
  }
  nameError.value = ''
  weightError.value = ''
  photoError.value = ''
  storageError.value = ''
  const name = form.value.name.trim()
  if (!name) {
    nameError.value = '请填写猫咪名字。'
    document.getElementById('cat-name')?.focus()
    return
  }
  const weight = parseCatWeight(form.value.weight)
  if (weight === 'invalid') {
    weightError.value = '体重请填写 0.1 到 15 kg，最多一位小数。'
    document.getElementById('cat-weight')?.focus()
    return
  }
  if (isReadingPhoto.value) {
    photoError.value = '照片还在处理中，请稍等一下。'
    return
  }
  if (decision.action === 'missing-original') {
    storageError.value = '原来的档案已经不在，没有另存为一份新档案。'
    return
  }

  // 同家庭重名且用户尚未确认「坚持使用」时，暂停一次并聚焦提醒卡片；用户坚持后记住选择不再提醒
  if (shouldWarnDuplicateName.value) {
    dupPromptHighlighted.value = true
    void nextTick(() => {
      document.getElementById('dup-name-warning')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    })
    return
  }

  const finalBreed =
    breedSelect.value === CUSTOM_BREED_VALUE ? customBreed.value.trim() : breedSelect.value.trim()

  const payload = {
    ...form.value,
    familyId: form.value.familyId || defaultFamilyId(),
    name,
    breed: finalBreed,
    weight,
  }

  isSaving.value = true
  try {
    const saved =
      decision.action === 'update'
        ? await api<Cat>(`/api/cats/${decision.id}`, { method: 'PATCH', body: payload })
        : await api<Cat>('/api/cats', { method: 'POST', body: payload })
    editingId.value = saved.id
    // 新建保存后，把这一格历史记录从「新建」改成「编辑这一份」，后退回来继续改的就是它，ID 不变。
    if (decision.action === 'create') {
      window.history.replaceState(null, '', `#/cats/${encodeURIComponent(saved.id)}/edit`)
    }
    archiveNotice.value = decision.action === 'update' ? '修改已保存。' : '档案已保存。'
    await Promise.all([refreshFamilies(), refreshCats()])
    navigate(`/cats/${encodeURIComponent(saved.id)}`)
  } catch (error) {
    storageError.value = errorText(error, '保存没有完成，你填写的内容还在。')
    if (storageError.value.includes('找不到')) {
      storageError.value = '原来的档案已经不在，没有另存为一份新档案。'
    }
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <section v-if="!currentUser" class="empty-state">
    <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
    <h1>请先登录</h1>
    <p>登录后才能建立或修改猫咪档案。</p>
    <div class="form-actions">
      <button class="btn btn-primary" type="button" @click="navigate('/login')">去登录</button>
    </div>
  </section>

  <section v-else-if="missing" class="empty-state">
    <div class="empty-illustration" aria-hidden="true"><BrandMark /></div>
    <h1>找不到这份档案</h1>
    <p>它可能已经被删除，或者不属于当前登录的账号。这里不会新建一份来代替它。</p>
    <div class="form-actions">
      <button class="btn btn-primary" type="button" @click="navigate('/cats')">返回猫咪列表</button>
    </div>
  </section>

  <template v-else>
    <button
      class="back-link"
      type="button"
      @click="navigate(editingId ? `/cats/${encodeURIComponent(editingId)}` : '/cats')"
    >
      ← {{ editingId ? '返回猫咪档案' : '返回猫咪列表' }}
    </button>

    <div class="page-header">
      <div>
        <p class="eyebrow">{{ editingId ? '更新成员资料' : '新建成员档案' }}</p>
        <h1>{{ editingId ? '编辑猫咪档案' : '创建猫咪档案' }}</h1>
        <p class="page-subtitle">
          带 <span class="required-mark">*</span> 的项目为必填，其他资料可随时在详情页补充完善。
        </p>
      </div>
    </div>

    <form novalidate @submit.prevent="saveCat">
      <section class="form-card">
        <div class="form-section-heading">
          <span class="section-badge-num">01</span>
          <div>
            <h2>基本资料</h2>
            <p>指定所属家庭，并记录猫咪的称呼、品种、生日与基础体态信息。</p>
          </div>
        </div>

        <div class="form-grid">
          <label v-if="families.length" class="field" for="cat-family">
            <span>所属家庭</span>
            <select id="cat-family" v-model="form.familyId">
              <option v-for="fam in families" :key="fam.id" :value="fam.id">
                {{ fam.name }}
              </option>
            </select>
            <small>可在「我的猫咪 → 管理家庭」中随时新建更多家庭。</small>
          </label>

          <label class="field" for="cat-name">
            <span>猫咪名字 <b>*</b></span>
            <input
              id="cat-name"
              v-model="form.name"
              type="text"
              maxlength="40"
              autocomplete="off"
              placeholder="例如：小橘"
              :aria-invalid="Boolean(nameError)"
            />
            <small v-if="nameError" id="name-error" class="field-error">{{ nameError }}</small>
          </label>

          <!-- 同家庭重名提醒（用户坚持使用后永久记住，不再提醒） -->
          <div
            v-if="shouldWarnDuplicateName"
            id="dup-name-warning"
            class="dup-warning-card field-wide"
            :class="{ 'is-highlighted': dupPromptHighlighted }"
            role="status"
          >
            <div>
              <strong>同家庭重名提醒</strong>
              <p>
                「{{ selectedFamilyName }}」中已经有一只叫「{{ form.name.trim() }}」的猫咪。如果你坚持在同一个家庭中使用相同的名字，点击右侧确认后将不再针对此名字提醒。
              </p>
            </div>
            <div class="dup-warning-actions">
              <button
                v-if="dupPromptHighlighted"
                class="btn btn-primary btn-xs"
                type="button"
                @click="insistAndSave"
              >
                坚持使用并保存
              </button>
              <button
                v-else
                class="btn btn-secondary btn-xs"
                type="button"
                @click="insistOnDuplicateName"
              >
                坚持使用此名字（不再提醒）
              </button>
            </div>
          </div>

          <div class="field">
            <label for="cat-breed"><span>品种</span></label>
            <select id="cat-breed" v-model="breedSelect" @change="onBreedSelectChange">
              <option value="">暂不填写</option>
              <option v-for="breed in COMMON_CAT_BREEDS" :key="breed" :value="breed">
                {{ breed }}
              </option>
              <option :value="CUSTOM_BREED_VALUE">其他 / 自己填写品种…</option>
            </select>
            <input
              v-if="breedSelect === CUSTOM_BREED_VALUE"
              id="cat-breed-custom"
              v-model="customBreed"
              class="breed-custom-input"
              type="text"
              maxlength="60"
              placeholder="请输入自定义品种名称，例如：波米拉猫、折耳银渐层"
              aria-label="自定义品种名称"
              @input="onCustomBreedInput"
            />
            <small>可从常见品种中选择，或选最后一项自行输入。</small>
          </div>

          <label class="field" for="cat-birthday">
            <span>出生日期</span>
            <input id="cat-birthday" v-model="form.birthday" type="date" :max="localToday()" />
          </label>

          <label class="field" for="cat-gender">
            <span>性别</span>
            <select id="cat-gender" v-model="form.gender">
              <option value="">暂不填写</option>
              <option value="公猫">公猫</option>
              <option value="母猫">母猫</option>
              <option value="未知">不确定</option>
            </select>
          </label>

          <label class="field" for="cat-weight">
            <span>当前体重 (kg)</span>
            <div class="input-with-unit">
              <input
                id="cat-weight"
                v-model="form.weight"
                type="number"
                inputmode="decimal"
                min="0.1"
                max="15"
                step="0.1"
                placeholder="例如：4.5"
                :aria-invalid="Boolean(weightError)"
              />
              <span class="input-unit" aria-hidden="true">kg</span>
            </div>
            <small id="weight-hint">选填，范围 0.1–15 kg，最多一位小数。此处不会自动生成带日期的体重历史。</small>
            <small v-if="weightError" id="weight-error" class="field-error">{{ weightError }}</small>
          </label>

          <label class="field field-wide" for="cat-personality">
            <span>性格关键词</span>
            <input
              id="cat-personality"
              v-model="form.personality"
              type="text"
              maxlength="100"
              placeholder="用顿号或逗号分隔，例如：亲人、爱晒太阳、慢热"
            />
          </label>
        </div>
      </section>

      <section class="form-card">
        <div class="form-section-heading">
          <span class="section-badge-num">02</span>
          <div>
            <h2>照片与照护备注</h2>
            <p>上传一张近期清晰照片，并记下饮食偏好、应激点或日常习惯。</p>
          </div>
        </div>

        <div class="form-grid">
          <div class="field field-wide">
            <span>猫咪照片</span>
            <div class="photo-picker">
              <div class="photo-preview">
                <img v-if="form.photo" :src="form.photo" :alt="`${form.name || '猫咪'}照片预览`" />
                <BrandMark v-else class="photo-placeholder-icon" />
              </div>
              <div class="photo-picker-copy">
                <input
                  id="cat-photo"
                  ref="photoInputRef"
                  class="file-input-hidden"
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/gif"
                  :disabled="isReadingPhoto"
                  @change="readPhoto"
                />
                <div class="photo-picker-actions">
                  <button
                    class="btn btn-secondary btn-sm"
                    type="button"
                    :disabled="isReadingPhoto"
                    @click="openPhotoPicker"
                  >
                    {{ isReadingPhoto ? '正在读取照片…' : form.photo ? '更换照片' : '选择一张照片' }}
                  </button>
                  <button
                    v-if="form.photo"
                    class="btn btn-secondary btn-sm"
                    type="button"
                    @click="reopenCropper"
                  >
                    裁剪调整
                  </button>
                  <button v-if="form.photo" class="text-button" type="button" @click="clearPhoto">
                    移除照片
                  </button>
                </div>
                <small>支持 JPG、PNG、WebP 或 GIF，最大 8 MB；选择后可自由拖动裁剪最满意的画面区域。</small>
                <small v-if="photoError" class="field-error">{{ photoError }}</small>
              </div>
            </div>
          </div>

          <label class="field field-wide" for="cat-notes">
            <span>想记下的话</span>
            <textarea
              id="cat-notes"
              v-model="form.notes"
              rows="4"
              maxlength="1000"
              placeholder="喜欢吃什么罐头、对哪些声音敏感、剪指甲或喂药有什么小技巧…"
            ></textarea>
            <small class="tabular">{{ form.notes.length }} / 1000 字</small>
          </label>
        </div>
      </section>

      <div v-if="storageError" class="notice notice-error" role="alert">
        <span>{{ storageError }}</span>
        <button type="button" aria-label="关闭提示" @click="storageError = ''">×</button>
      </div>

      <div class="form-footer-bar">
        <button
          class="btn btn-secondary"
          type="button"
          :disabled="isSaving"
          @click="navigate(editingId ? `/cats/${encodeURIComponent(editingId)}` : '/cats')"
        >
          取消
        </button>
        <button class="btn btn-primary" type="submit" :disabled="isSaving || isReadingPhoto">
          {{ isSaving ? '正在保存…' : editingId ? '保存修改' : '保存档案' }}
        </button>
      </div>
    </form>

    <PhotoCropModal
      v-if="pendingCropSrc"
      :image-src="pendingCropSrc"
      @cancel="cancelCrop"
      @confirm="applyCroppedPhoto"
    />
  </template>
</template>
