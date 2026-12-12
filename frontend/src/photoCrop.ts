export type CropAspect = '1:1' | '4:3' | 'free'
export type CropHandle = 'nw' | 'ne' | 'sw' | 'se'

/** Normalized crop box within [0, 1] x [0, 1] of the image. */
export type CropRect = {
  x: number
  y: number
  w: number
  h: number
}

export function aspectNumber(aspect: CropAspect): number | null {
  if (aspect === '1:1') return 1
  if (aspect === '4:3') return 4 / 3
  return null
}

/** Build a centered initial crop box inside an image of (imgW, imgH). */
export function initialCropRect(imgW: number, imgH: number, aspect: CropAspect): CropRect {
  if (imgW <= 0 || imgH <= 0) return { x: 0.1, y: 0.1, w: 0.8, h: 0.8 }
  const ratio = aspectNumber(aspect)
  if (ratio === null) {
    return { x: 0.08, y: 0.08, w: 0.84, h: 0.84 }
  }
  const margin = 0.86
  let pxW = imgW * margin
  let pxH = pxW / ratio
  if (pxH > imgH * margin) {
    pxH = imgH * margin
    pxW = pxH * ratio
  }
  const w = Math.min(1, pxW / imgW)
  const h = Math.min(1, pxH / imgH)
  return {
    x: Math.max(0, (1 - w) / 2),
    y: Math.max(0, (1 - h) / 2),
    w,
    h,
  }
}

/** Move a normalized crop box by display-pixel deltas, clamped inside [0, 1]. */
export function moveCropRect(
  start: CropRect,
  dxPx: number,
  dyPx: number,
  displayW: number,
  displayH: number,
): CropRect {
  if (displayW <= 0 || displayH <= 0) return start
  const maxX = Math.max(0, 1 - start.w)
  const maxY = Math.max(0, 1 - start.h)
  const nextX = Math.min(maxX, Math.max(0, start.x + dxPx / displayW))
  const nextY = Math.min(maxY, Math.max(0, start.y + dyPx / displayH))
  return { x: nextX, y: nextY, w: start.w, h: start.h }
}

/** Resize a normalized crop box from a corner handle with optional fixed visual aspect ratio. */
export function resizeCropRect(
  start: CropRect,
  handle: CropHandle,
  dxPx: number,
  dyPx: number,
  displayW: number,
  displayH: number,
  aspect: CropAspect,
  minSizePx = 48,
): CropRect {
  if (displayW <= 0 || displayH <= 0) return start

  const sx = start.x * displayW
  const sy = start.y * displayH
  const sw = start.w * displayW
  const sh = start.h * displayH

  const dirX = handle === 'ne' || handle === 'se' ? 1 : -1
  const dirY = handle === 'sw' || handle === 'se' ? 1 : -1

  // Anchor is the corner diagonally opposite to the dragged handle.
  const ax = dirX > 0 ? sx : sx + sw
  const ay = dirY > 0 ? sy : sy + sh

  const availW = dirX > 0 ? displayW - ax : ax
  const availH = dirY > 0 ? displayH - ay : ay

  const ratio = aspectNumber(aspect)
  let nextW: number
  let nextH: number

  if (ratio !== null) {
    const maxW = Math.min(availW, availH * ratio)
    const minW = Math.min(maxW, Math.max(minSizePx, minSizePx * ratio))
    const candFromX = sw + dirX * dxPx
    const candFromY = (sh + dirY * dyPx) * ratio
    const chosen = Math.abs(dxPx) >= Math.abs(dyPx) ? candFromX : candFromY
    nextW = Math.min(maxW, Math.max(minW, chosen))
    nextH = nextW / ratio
  } else {
    const minW = Math.min(availW, minSizePx)
    const minH = Math.min(availH, minSizePx)
    nextW = Math.min(availW, Math.max(minW, sw + dirX * dxPx))
    nextH = Math.min(availH, Math.max(minH, sh + dirY * dyPx))
  }

  const nextX = dirX > 0 ? ax : ax - nextW
  const nextY = dirY > 0 ? ay : ay - nextH

  return {
    x: Math.max(0, Math.min(1, nextX / displayW)),
    y: Math.max(0, Math.min(1, nextY / displayH)),
    w: Math.max(0, Math.min(1, nextW / displayW)),
    h: Math.max(0, Math.min(1, nextH / displayH)),
  }
}

/** Convert normalized crop box into exact natural-image source pixel bounds + capped output size. */
export function cropPixelBounds(
  crop: CropRect,
  naturalW: number,
  naturalH: number,
  maxOutputEdge = 1000,
) {
  const sx = Math.max(0, Math.min(naturalW - 1, Math.round(crop.x * naturalW)))
  const sy = Math.max(0, Math.min(naturalH - 1, Math.round(crop.y * naturalH)))
  const sw = Math.max(1, Math.min(naturalW - sx, Math.round(crop.w * naturalW)))
  const sh = Math.max(1, Math.min(naturalH - sy, Math.round(crop.h * naturalH)))
  const scale = Math.min(1, maxOutputEdge / Math.max(sw, sh))
  const outW = Math.max(1, Math.round(sw * scale))
  const outH = Math.max(1, Math.round(sh * scale))
  return { sx, sy, sw, sh, outW, outH }
}
