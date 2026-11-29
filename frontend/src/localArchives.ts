import type { Cat } from './types'

const STORAGE_KEY = 'miaojia-cat-archives-v1'

export function readLocalCats(): Cat[] {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (!saved) return []
    const parsed: unknown = JSON.parse(saved)
    if (!Array.isArray(parsed)) return []
    return parsed.filter((item): item is Cat => Boolean(
      item && typeof item === 'object' && typeof item.id === 'string' && typeof item.name === 'string',
    ))
  } catch {
    return []
  }
}

export function removeLocalCats(ids: string[]) {
  const drop = new Set(ids)
  const remaining = readLocalCats().filter((cat) => !drop.has(cat.id))
  localStorage.setItem(STORAGE_KEY, JSON.stringify(remaining))
}
