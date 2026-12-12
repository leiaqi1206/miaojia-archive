import assert from 'node:assert/strict'
import test from 'node:test'
import { cropPixelBounds, initialCropRect, moveCropRect, resizeCropRect } from './photoCrop.ts'

test('initialCropRect creates centered square inside landscape image', () => {
  const rect = initialCropRect(1600, 800, '1:1')
  const pxW = rect.w * 1600
  const pxH = rect.h * 800
  assert.ok(Math.abs(pxW - pxH) < 1, `expected square, got ${pxW}x${pxH}`)
  assert.ok(Math.abs(rect.x + rect.w / 2 - 0.5) < 1e-6)
  assert.ok(Math.abs(rect.y + rect.h / 2 - 0.5) < 1e-6)
})

test('moveCropRect clamps strictly inside image bounds', () => {
  const start = { x: 0.25, y: 0.25, w: 0.5, h: 0.5 }
  const movedRight = moveCropRect(start, 999, 999, 400, 400)
  assert.equal(movedRight.x, 0.5)
  assert.equal(movedRight.y, 0.5)
  const movedLeft = moveCropRect(start, -999, -999, 400, 400)
  assert.equal(movedLeft.x, 0)
  assert.equal(movedLeft.y, 0)
})

test('resizeCropRect preserves 4:3 aspect ratio and pins opposite corner', () => {
  const start = initialCropRect(400, 300, '4:3')
  const resized = resizeCropRect(start, 'se', -60, -20, 400, 300, '4:3')
  assert.ok(Math.abs(resized.x - start.x) < 1e-6)
  assert.ok(Math.abs(resized.y - start.y) < 1e-6)
  const ratio = (resized.w * 400) / (resized.h * 300)
  assert.ok(Math.abs(ratio - 4 / 3) < 0.01, `expected 4:3 ratio, got ${ratio}`)
})

test('cropPixelBounds caps output edge to maxOutputEdge', () => {
  const bounds = cropPixelBounds({ x: 0.1, y: 0.2, w: 0.5, h: 0.5 }, 4000, 3000, 1000)
  assert.equal(bounds.sx, 400)
  assert.equal(bounds.sy, 600)
  assert.equal(bounds.sw, 2000)
  assert.equal(bounds.sh, 1500)
  assert.equal(bounds.outW, 1000)
  assert.equal(bounds.outH, 750)
})
