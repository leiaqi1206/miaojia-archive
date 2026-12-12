import { ref } from 'vue'
import { api } from './api'
import { currentUser } from './session'
import type { Family } from './types'

export const families = ref<Family[]>([])
export const activeFamilyId = ref<string>('all')

export function resetFamilies() {
  families.value = []
  activeFamilyId.value = 'all'
}

export async function refreshFamilies() {
  if (!currentUser.value) {
    resetFamilies()
    return
  }
  const requestedFor = currentUser.value.id
  try {
    const loaded = await api<Family[]>('/api/families')
    if (currentUser.value?.id !== requestedFor) return
    families.value = loaded
    if (activeFamilyId.value !== 'all' && !loaded.some((f) => f.id === activeFamilyId.value)) {
      activeFamilyId.value = 'all'
    }
  } catch {
    // 保持当前列表，错误提示由具体操作反馈
  }
}

export async function createFamily(name: string): Promise<Family> {
  const created = await api<Family>('/api/families', { method: 'POST', body: { name } })
  await refreshFamilies()
  return created
}

export async function renameFamily(familyId: string, name: string): Promise<Family> {
  const updated = await api<Family>(`/api/families/${encodeURIComponent(familyId)}`, {
    method: 'PATCH',
    body: { name },
  })
  await refreshFamilies()
  return updated
}

export async function deleteFamily(familyId: string): Promise<void> {
  await api(`/api/families/${encodeURIComponent(familyId)}`, { method: 'DELETE' })
  if (activeFamilyId.value === familyId) activeFamilyId.value = 'all'
  await refreshFamilies()
}
