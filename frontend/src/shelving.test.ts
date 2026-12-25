import { describe, expect, it } from 'vitest'
import {
  deweyNumberDivision,
  homeLocationSummary,
  parseTagsInput,
  shelfSummary,
  suggestCallNumber,
} from './shelving'

describe('shelving helpers', () => {
  it('suggests a shelf code from collection and author surname', () => {
    expect(suggestCallNumber('YA Fiction', 'Neal Shusterman')).toBe('YA SHU')
    expect(suggestCallNumber('Fiction', 'Ursula K. Le Guin')).toBe('FIC GUI')
    expect(suggestCallNumber('Reference', '  ')).toBe('')
    expect(suggestCallNumber('Non-Fiction', 'Neal Shusterman')).toBe('')
    expect(suggestCallNumber('Unknown', 'Neal Shusterman')).toBe('')
  })

  it('maps strict Dewey numbers to their owning division', () => {
    expect(deweyNumberDivision('813.6')).toBe(810)
    expect(deweyNumberDivision('813')).toBe(810)
    expect(deweyNumberDivision('005.133')).toBe(0)
    expect(deweyNumberDivision('510')).toBe(510)
    expect(deweyNumberDivision('51.3')).toBeNull()
    expect(deweyNumberDivision('abc')).toBeNull()
  })

  it('formats a compact shelf summary with local shelving and DDC', () => {
    const division = { id: 810, code: '810', label: 'American Literature in English', class_id: 800 }
    expect(
      shelfSummary({
        division,
        dewey_number: '813.6',
        collection: 'YA Fiction',
        call_number: 'YA SHU',
      }),
    ).toBe('YA Fiction · YA SHU · DDC 813.6')
    expect(
      shelfSummary({ division, dewey_number: '813.6', collection: null, call_number: null }),
    ).toBe('810 American Literature in English · DDC 813.6')
    expect(
      shelfSummary({ division, dewey_number: null, collection: null, call_number: null }),
    ).toBe('810 American Literature in English')
    expect(
      shelfSummary({ division, dewey_number: null, collection: 'Reference', call_number: 'REF SHU' }),
    ).toBe('Reference · REF SHU')
  })

  it('formats optional home room / shelf / box location', () => {
    expect(
      homeLocationSummary({ home_room: 'Living room', home_shelf: 'Shelf 2', home_box: null }),
    ).toBe('Living room · Shelf 2')
    expect(
      homeLocationSummary({ home_room: null, home_shelf: null, home_box: 'Box A' }),
    ).toBe('Box A')
    expect(homeLocationSummary({ home_room: null, home_shelf: null, home_box: null })).toBe('')
  })

  it('parses comma-separated tags with trimming and case-insensitive dedupe', () => {
    expect(parseTagsInput(' favorites,  Signed  Copy, favorites, , ')).toEqual([
      'favorites',
      'Signed Copy',
    ])
    expect(parseTagsInput(' , ')).toEqual([])
  })
})
