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

export function matchingFamilyNameIds(
  name: string,
  familyId: string,
  cats: { id: string; name: string; familyId?: string }[],
  excludeId = '',
): string[] {
  const normalized = name.trim().toLocaleLowerCase()
  if (!normalized || !familyId) return []
  return cats
    .filter(
      (cat) =>
        cat.id !== excludeId &&
        (cat.familyId ?? '') === familyId &&
        cat.name.trim().toLocaleLowerCase() === normalized,
    )
    .map((cat) => cat.id)
}

const DUP_ACK_KEY = 'miaojia-dup-name-ack'

function ackKey(userId: string, familyId: string, name: string): string {
  return `${userId}::${familyId}::${name.trim().toLocaleLowerCase()}`
}

function readAckSet(): Set<string> {
  try {
    const raw = localStorage.getItem(DUP_ACK_KEY)
    if (!raw) return new Set()
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? new Set(parsed.filter((v): v is string => typeof v === 'string')) : new Set()
  } catch {
    return new Set()
  }
}

export function isDuplicateNameAcknowledged(userId: string, familyId: string, name: string): boolean {
  if (!userId || !familyId || !name.trim()) return false
  return readAckSet().has(ackKey(userId, familyId, name))
}

export function acknowledgeDuplicateName(userId: string, familyId: string, name: string): void {
  if (!userId || !familyId || !name.trim()) return
  try {
    const set = readAckSet()
    set.add(ackKey(userId, familyId, name))
    localStorage.setItem(DUP_ACK_KEY, JSON.stringify([...set]))
  } catch {
    // localStorage 不可用时降级静默处理
  }
}
