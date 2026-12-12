<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  cropPixelBounds,
  initialCropRect,
  moveCropRect,
  resizeCropRect,
  type CropAspect,
  type CropHandle,
  type CropRect,
} from '../photoCrop'

const props = defineProps<{
  imageSrc: string
}>()

const emit = defineEmits<{
  cancel: []
  confirm: [croppedDataUrl: string]
}>()

const imgRef = ref<HTMLImageElement | null>(null)
const naturalW = ref(0)
const naturalH = ref(0)
const aspect = ref<CropAspect>('1:1')
const crop = ref<CropRect>({ x: 0.1, y: 0.1, w: 0.8, h: 0.8 })
const cropError = ref('')
const isConfirming = ref(false)

type DragState =
  | {
      mode: 'move'
      startX: number
      startY: number
      startCrop: CropRect
      displayW: number
      displayH: number
      pointerId: number
      target: HTMLElement
    }
  | {
      mode: 'resize'
      handle: CropHandle
      startX: number
      startY: number
      startCrop: CropRect
      displayW: number
      displayH: number
      pointerId: number
      target: HTMLElement
    }

let drag: DragState | null = null

const ratioOptions: { id: CropAspect; label: string }[] = [
  { id: '1:1', label: '1:1 正方形' },
  { id: '4:3', label: '4:3 卡片' },
  { id: 'free', label: '自由裁剪' },
]

const selectionStyle = computed(() => ({
  left: `${crop.value.x * 100}%`,
  top: `${crop.value.y * 100}%`,
  width: `${crop.value.w * 100}%`,
  height: `${crop.value.h * 100}%`,
}))

const outputInfo = computed(() => {
  if (!naturalW.value || !naturalH.value) return ''
  const b = cropPixelBounds(crop.value, naturalW.value, naturalH.value, 1000)
  return `${b.outW} × ${b.outH} px`
})

function resetCrop(nextAspect: CropAspect = aspect.value) {
  aspect.value = nextAspect
  if (naturalW.value > 0 && naturalH.value > 0) {
    crop.value = initialCropRect(naturalW.value, naturalH.value, nextAspect)
  }
}

function onImageLoad() {
  const el = imgRef.value
  if (!el) return
  naturalW.value = el.naturalWidth
  naturalH.value = el.naturalHeight
  cropError.value = ''
  resetCrop(aspect.value)
}

function onImageError() {
  cropError.value = '图片加载失败，请取消后换一张图片试试。'
}

watch(
  () => props.imageSrc,
  () => {
    naturalW.value = 0
    naturalH.value = 0
    cropError.value = ''
  },
)

function startMove(event: PointerEvent) {
  const el = imgRef.value
  if (!el || !naturalW.value) return
  event.preventDefault()
  const target = event.currentTarget as HTMLElement
  target.setPointerCapture?.(event.pointerId)
  drag = {
    mode: 'move',
    startX: event.clientX,
    startY: event.clientY,
    startCrop: { ...crop.value },
    displayW: el.clientWidth,
    displayH: el.clientHeight,
    pointerId: event.pointerId,
    target,
  }
}

function startResize(handle: CropHandle, event: PointerEvent) {
  const el = imgRef.value
  if (!el || !naturalW.value) return
  event.preventDefault()
  event.stopPropagation()
  const target = event.currentTarget as HTMLElement
  target.setPointerCapture?.(event.pointerId)
  drag = {
    mode: 'resize',
    handle,
    startX: event.clientX,
    startY: event.clientY,
    startCrop: { ...crop.value },
    displayW: el.clientWidth,
    displayH: el.clientHeight,
    pointerId: event.pointerId,
    target,
  }
}

function onPointerMove(event: PointerEvent) {
  if (!drag) return
  const dx = event.clientX - drag.startX
  const dy = event.clientY - drag.startY
  if (drag.mode === 'move') {
    crop.value = moveCropRect(drag.startCrop, dx, dy, drag.displayW, drag.displayH)
  } else {
    crop.value = resizeCropRect(
      drag.startCrop,
      drag.handle,
      dx,
      dy,
      drag.displayW,
      drag.displayH,
      aspect.value,
    )
  }
}

function endDrag() {
  if (!drag) return
  try {
    drag.target.releasePointerCapture?.(drag.pointerId)
  } catch {
    // 忽略未捕获的指针释放
  }
  drag = null
}

function confirmCrop() {
  const el = imgRef.value
  if (!el || !naturalW.value || !naturalH.value || isConfirming.value) return
  isConfirming.value = true
  cropError.value = ''
  try {
    const { sx, sy, sw, sh, outW, outH } = cropPixelBounds(
      crop.value,
      naturalW.value,
      naturalH.value,
      1000,
    )
    const canvas = document.createElement('canvas')
    canvas.width = outW
    canvas.height = outH
    const ctx = canvas.getContext('2d')
    if (!ctx) {
      cropError.value = '浏览器暂时无法处理这张图片，请稍后重试。'
      return
    }
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, outW, outH)
    ctx.drawImage(el, sx, sy, sw, sh, 0, 0, outW, outH)
    const dataUrl = canvas.toDataURL('image/jpeg', 0.86)
    emit('confirm', dataUrl)
  } catch {
    cropError.value = '裁剪失败，请换一张图片试试。'
  } finally {
    isConfirming.value = false
  }
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    emit('cancel')
  }
}

let prevOverflow = ''

onMounted(() => {
  prevOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', endDrag)
  window.addEventListener('pointercancel', endDrag)
})

onBeforeUnmount(() => {
  document.body.style.overflow = prevOverflow
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pointermove', onPointerMove)
  window.removeEventListener('pointerup', endDrag)
  window.removeEventListener('pointercancel', endDrag)
})
</script>

<template>
  <Teleport to="body">
    <div
      class="crop-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="crop-modal-title"
      @click.self="emit('cancel')"
    >
      <div class="crop-modal">
        <div class="crop-modal-head">
          <div>
            <h2 id="crop-modal-title">裁剪猫咪照片</h2>
            <p>拖动选框或拉动四个边角，选取最适合展示猫咪的画面区域。</p>
          </div>
          <button
            class="crop-close-btn"
            type="button"
            aria-label="关闭裁剪窗口"
            @click="emit('cancel')"
          >
            ×
          </button>
        </div>

        <div class="crop-toolbar">
          <div class="crop-ratio-tabs" role="group" aria-label="裁剪比例">
            <button
              v-for="opt in ratioOptions"
              :key="opt.id"
              class="crop-ratio-btn"
              :class="{ 'is-active': aspect === opt.id }"
              type="button"
              @click="resetCrop(opt.id)"
            >
              {{ opt.label }}
            </button>
          </div>

          <div class="crop-toolbar-right">
            <span v-if="outputInfo" class="crop-dims tabular">{{ outputInfo }}</span>
            <button class="btn btn-secondary btn-xs" type="button" @click="resetCrop(aspect)">
              重置选区
            </button>
          </div>
        </div>

        <div class="crop-stage">
          <div class="crop-image-wrap">
            <img
              ref="imgRef"
              :src="imageSrc"
              alt="待裁剪的猫咪照片"
              draggable="false"
              @load="onImageLoad"
              @error="onImageError"
            />
            <div
              v-if="naturalW > 0"
              class="crop-selection"
              :style="selectionStyle"
              @pointerdown="startMove"
            >
              <div class="crop-grid" aria-hidden="true">
                <span class="crop-grid-v1"></span>
                <span class="crop-grid-v2"></span>
                <span class="crop-grid-h1"></span>
                <span class="crop-grid-h2"></span>
              </div>
              <button
                class="crop-handle crop-handle-nw"
                type="button"
                aria-label="调整左上角裁剪范围"
                @pointerdown="startResize('nw', $event)"
              ></button>
              <button
                class="crop-handle crop-handle-ne"
                type="button"
                aria-label="调整右上角裁剪范围"
                @pointerdown="startResize('ne', $event)"
              ></button>
              <button
                class="crop-handle crop-handle-sw"
                type="button"
                aria-label="调整左下角裁剪范围"
                @pointerdown="startResize('sw', $event)"
              ></button>
              <button
                class="crop-handle crop-handle-se"
                type="button"
                aria-label="调整右下角裁剪范围"
                @pointerdown="startResize('se', $event)"
              ></button>
            </div>
          </div>
        </div>

        <p v-if="cropError" class="field-error" style="padding: 0 24px">{{ cropError }}</p>

        <div class="crop-modal-foot">
          <button class="btn btn-secondary btn-sm" type="button" @click="emit('cancel')">
            取消
          </button>
          <button
            class="btn btn-primary btn-sm"
            type="button"
            :disabled="!naturalW || isConfirming"
            @click="confirmCrop"
          >
            {{ isConfirming ? '正在生成…' : '确认使用此区域' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
