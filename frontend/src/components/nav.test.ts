import { describe, expect, it } from 'vitest'
import { pageTitle } from './nav'

describe('pageTitle', () => {
  it('names the page from the menu', () => {
    expect(pageTitle('/')).toBe('Dashboard')
    expect(pageTitle('/results')).toBe('Results')
    expect(pageTitle('/results/12')).toBe('Results')
    expect(pageTitle('/sensitivity/3')).toBe('Sensitivity')
    expect(pageTitle('/environments/4')).toBe('Environments')
  })
  it('does not confuse similar prefixes and says so for unknown pages', () => {
    expect(pageTitle('/resultsX')).toBe('Not found')
    expect(pageTitle('/nope')).toBe('Not found')
  })
})
