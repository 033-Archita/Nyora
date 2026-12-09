import { expect, test } from 'vitest';
import { highlightedParts, treatmentStyle } from './helpers';

test('treatment labels include a word marker', () => {
  expect(treatmentStyle('overruled')).toEqual({ icon: '⊘', className: 'overruled' });
  expect(treatmentStyle('not a label').className).toBe('cited');
});

test('highlight offsets preserve untouched text', () => {
  expect(highlightedParts('read the rule', [[9, 13]])).toEqual([
    { text: 'read the ', highlighted: false }, { text: 'rule', highlighted: true },
  ]);
});
