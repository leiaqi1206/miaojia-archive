import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { decideArchiveSave, matchingFamilyNameIds, matchingNameIds } from './archiveSave.ts'

describe('decideArchiveSave', () => {
  it('ignores a second save while the first is still running', () => {
    assert.deepEqual(decideArchiveSave('cat-1', true, [{ id: 'cat-1' }]), { action: 'ignore-in-flight' })
  })

  it('updates the original id when that archive still exists', () => {
    assert.deepEqual(decideArchiveSave('cat-1', false, [{ id: 'cat-1' }, { id: 'cat-2' }]), {
      action: 'update',
      id: 'cat-1',
    })
  })

  it('does not create a replacement when the original archive is gone', () => {
    assert.deepEqual(decideArchiveSave('missing', false, [{ id: 'cat-1' }]), { action: 'missing-original' })
  })

  it('creates a new archive only when there is no current id', () => {
    assert.deepEqual(decideArchiveSave('', false, [{ id: 'cat-1' }]), { action: 'create' })
  })
})

describe('matchingNameIds', () => {
  const cats = [
    { id: 'a', name: ' 小橘 ' },
    { id: 'b', name: '小橘' },
    { id: 'c', name: '奶盖' },
  ]

  it('treats the same trimmed name as a possible duplicate, including case', () => {
    assert.deepEqual(matchingNameIds('小橘', cats), ['a', 'b'])
    assert.deepEqual(matchingNameIds('NaiGai', [{ id: 'd', name: 'naigai' }]), ['d'])
  })

  it('excludes the archive currently being edited', () => {
    assert.deepEqual(matchingNameIds('小橘', cats, 'a'), ['b'])
  })

  it('does not treat a blank name as a match', () => {
    assert.deepEqual(matchingNameIds('   ', [{ id: 'a', name: '' }]), [])
  })
})

describe('matchingFamilyNameIds', () => {
  const cats = [
    { id: 'a', name: '雪球', familyId: 'fam-1' },
    { id: 'b', name: '雪球', familyId: 'fam-2' },
    { id: 'c', name: '年糕', familyId: 'fam-1' },
  ]

  it('matches duplicates only within the same family', () => {
    assert.deepEqual(matchingFamilyNameIds('雪球', 'fam-1', cats), ['a'])
    assert.deepEqual(matchingFamilyNameIds('雪球', 'fam-2', cats), ['b'])
    assert.deepEqual(matchingFamilyNameIds('雪球', 'fam-3', cats), [])
  })

  it('excludes the cat currently being edited', () => {
    assert.deepEqual(matchingFamilyNameIds('雪球', 'fam-1', cats, 'a'), [])
  })
})
