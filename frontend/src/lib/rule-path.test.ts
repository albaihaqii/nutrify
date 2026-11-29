import { describe, expect, it } from 'vitest'
import { featureName, ruleStepLabel } from './rule-path'

describe('featureName', () => {
  it('writes a feature like the tree diagram', () => {
    expect(featureName('mean_r')).toBe('Mean_R')
    expect(featureName('lab_b')).toBe('Lab_b')
    expect(featureName('lab_a_std')).toBe('Lab_a_std')
    expect(featureName('yellow_frac')).toBe('Yellow_frac')
  })

  it('still writes a name it does not know in the same style', () => {
    expect(featureName('some_new_feature')).toBe('Some_NEW_FEATURE')
  })
})

describe('ruleStepLabel', () => {
  it('shows the operator as a sign and the threshold with two decimals', () => {
    expect(
      ruleStepLabel({ feature: 'mean_r', operator: '<=', threshold: 144.55 })
    ).toBe('Mean_R ≤ 144,55')
    expect(
      ruleStepLabel({ feature: 'mean_r', operator: '>', threshold: 95.75 })
    ).toBe('Mean_R > 95,75')
  })
})
