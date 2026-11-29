import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { emptySchedule, formatDate, intervalLabel, localToday, scheduleSummary, schedulePayload } from './dates.ts'

describe('localToday', () => {
  it('returns the local calendar date as YYYY-MM-DD', () => {
    assert.match(localToday(), /^\d{4}-\d{2}-\d{2}$/)
    const now = new Date()
    assert.equal(Number(localToday().slice(8, 10)), now.getDate())
  })
})

describe('formatDate', () => {
  it('does not shift a plain date through UTC', () => {
    assert.match(formatDate('2026-03-01'), /2026.*3.*1/)
  })
  it('says the value is missing instead of inventing one', () => {
    assert.equal(formatDate(''), '还没有填写')
    assert.equal(formatDate(null), '还没有填写')
  })
})

describe('schedulePayload', () => {
  it('sends no schedule when there is no next date', () => {
    assert.deepEqual(schedulePayload({ ...emptySchedule(), nextOn: '' }), { nextOn: null, intervalUnit: null, intervalCount: null, leadDays: 0 })
  })
  it('defaults to a one-time reminder, not a repeating one', () => {
    assert.equal(emptySchedule().intervalUnit, '')
    const payload = schedulePayload({ nextOn: '2026-05-01', intervalUnit: '', intervalCount: '1', leadDays: '7' })
    assert.deepEqual(payload, { nextOn: '2026-05-01', intervalUnit: '', intervalCount: null, leadDays: 7 })
  })
  it('keeps interval and lead time as two separate numbers', () => {
    const payload = schedulePayload({ nextOn: '2026-05-01', intervalUnit: 'month', intervalCount: '3', leadDays: '7' })
    assert.deepEqual(payload, { nextOn: '2026-05-01', intervalUnit: 'month', intervalCount: 3, leadDays: 7 })
  })
  it('does not turn a blank lead time into 0', () => {
    const payload = schedulePayload({ nextOn: '2026-05-01', intervalUnit: 'week', intervalCount: '2', leadDays: '  ' })
    assert.equal(payload.leadDays, null)
  })
  it('lets the server reject a blank interval instead of sending 0', () => {
    const payload = schedulePayload({ nextOn: '2026-05-01', intervalUnit: 'year', intervalCount: '', leadDays: '3' })
    assert.equal(payload.intervalCount, null)
  })
})

describe('scheduleSummary and intervalLabel', () => {
  it('names the repeat rule and the lead time separately', () => {
    assert.equal(intervalLabel('month', 3), '每 3 个月')
    assert.match(scheduleSummary('下一次', '2026-05-01', 'month', 3, 7), /每 3 个月 · 提前 7 天$/)
  })
  it('says a reminder is one-time when there is no interval', () => {
    assert.match(scheduleSummary('复诊', '2026-05-01', null, null, 2), /只提醒这一次 · 提前 2 天$/)
  })
})
