import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { parseCatWeight } from './catWeight.ts'

describe('parseCatWeight', () => {
  it('keeps an empty weight empty instead of inventing one', () => {
    assert.equal(parseCatWeight(''), null)
    assert.equal(parseCatWeight('   '), null)
    assert.equal(parseCatWeight(null), null)
  })
  it('accepts 0.1 to 15 kg with at most one decimal', () => {
    assert.equal(parseCatWeight('0.1'), 0.1)
    assert.equal(parseCatWeight('4.5'), 4.5)
    assert.equal(parseCatWeight('15'), 15)
  })
  it('rejects zero, negatives, too large values and extra decimals', () => {
    for (const value of ['0', '-1', '15.1', '20', '4.55', 'abc', '1e1']) {
      assert.equal(parseCatWeight(value), 'invalid', value)
    }
  })
})
