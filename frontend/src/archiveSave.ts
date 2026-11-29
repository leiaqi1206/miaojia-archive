export type ArchiveId = { id: string }

export type SaveDecision =
  | { action: 'ignore-in-flight' }
  | { action: 'update'; id: string }
  | { action: 'missing-original' }
  | { action: 'create' }

/** 同一份档案只看 ID。名字相同仍可以是另一只猫。 */
export function decideArchiveSave(editingId: string, isSaving: boolean, cats: ArchiveId[]): SaveDecision {
  if (isSaving) return { action: 'ignore-in-flight' }
  if (!editingId) return { action: 'create' }
  if (cats.some((cat) => cat.id === editingId)) return { action: 'update', id: editingId }
  return { action: 'missing-original' }
}

export function matchingNameIds(name: string, cats: { id: string; name: string }[], excludeId = ''): string[] {
  const normalized = name.trim().toLocaleLowerCase()
  if (!normalized) return []
  return cats
    .filter((cat) => cat.id !== excludeId && cat.name.trim().toLocaleLowerCase() === normalized)
    .map((cat) => cat.id)
}
