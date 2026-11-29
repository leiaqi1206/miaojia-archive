export const MIN_CAT_WEIGHT_KG = 0.1
export const MAX_CAT_WEIGHT_KG = 15

export function parseCatWeight(value: string | number | null): number | null | 'invalid' {
  const trimmed = String(value ?? '').trim()
  if (!trimmed) return null
  if (!/^(?:0|[1-9]\d?)(?:\.\d)?$/.test(trimmed)) return 'invalid'
  const weight = Number(trimmed)
  if (weight < MIN_CAT_WEIGHT_KG || weight > MAX_CAT_WEIGHT_KG) return 'invalid'
  return weight
}
