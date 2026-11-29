import type { ScheduleInput } from './types'

export function localToday() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

export function formatDate(value: string | null | undefined) {
  if (!value) return '还没有填写'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (!match) return value
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
  return new Intl.DateTimeFormat('zh-CN', { year: 'numeric', month: 'long', day: 'numeric' }).format(date)
}

export function intervalLabel(unit: string | null, count: number | null) {
  if (!unit || !count) return ''
  const name = unit === 'week' ? '周' : unit === 'month' ? '个月' : '年'
  return `每 ${count} ${name}`
}

export function emptySchedule(): ScheduleInput {
  return { nextOn: '', intervalUnit: '', intervalCount: '1', leadDays: '7' }
}

export function schedulePayload(input: ScheduleInput) {
  if (!input.nextOn) return { nextOn: null, intervalUnit: null, intervalCount: null, leadDays: 0 }
  // 提前天数留空时不替用户填 0，交给服务器提示；只提醒一次时不发送间隔。
  const lead = input.leadDays.trim() === '' ? null : Number(input.leadDays)
  if (!input.intervalUnit) return { nextOn: input.nextOn, intervalUnit: '', intervalCount: null, leadDays: lead }
  return {
    nextOn: input.nextOn,
    intervalUnit: input.intervalUnit,
    intervalCount: input.intervalCount.trim() === '' ? null : Number(input.intervalCount),
    leadDays: lead,
  }
}

export function scheduleSummary(label: string, nextOn: string, unit: string | null, count: number | null, leadDays: number) {
  const repeat = unit && count ? intervalLabel(unit, count) : '只提醒这一次'
  return `${label} ${formatDate(nextOn)} · ${repeat} · 提前 ${leadDays} 天`
}
