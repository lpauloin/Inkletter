// The reading of a feed that takes a hashtag up to the next space, case for
// case with `tests/md_to_post/test_md_to_post_hashtags_to_space.py`:
// the renders are held by the parity scenarios, the reading itself here.

import { describe, expect, test } from 'vitest';
import { hashtagRuns } from '../src/index.js';

describe('a hashtag runs from its sign to the next space', () => {
  test.each([
    ['C#x', [['C', false], ['#x', true]]],
    ['(#parenthese) ok', [['(', false], ['#parenthese)', true], [' ok', false]]],
    ['#emoji😀fin', [['#emoji😀fin', true]]],
    ['#équipe_rh #2026 #a_b', [['#équipe_rh', true], [' ', false], ['#2026', true], [' ', false], ['#a_b', true]]],
    ['C# est', [['C# est', false]]],
    ['x #a\nb', [['x ', false], ['#a', true], ['\nb', false]]],
    ['a\u00a0#b', [['a\u00a0', false], ['#b', true]]],
    ['#a\u3000b', [['#a', true], ['\u3000b', false]]],
    ['#a\u2028b', [['#a', true], ['\u2028b', false]]],
    ['#a\u200bb', [['#a\u200bb', true]]],
  ] as const)('%j', (text, runs) => {
    expect(hashtagRuns(text)[0]).toEqual(runs);
  });

  test('a text written inside a hashtag continues it up to its space', () => {
    expect(hashtagRuns('😀fin suite', true)).toEqual([[['😀fin', true], [' suite', false]], false]);
  });

  test.each([
    ['mot #tag', false, true],
    ['#tag fin', false, false],
    ['fin#', false, true],
    ['suite', true, true],
    ['suite fin', true, false],
    ['', true, true],
    ['', false, false],
  ] as const)('%j, opened %s, ends open: %s', (text, opened, leftOpen) => {
    expect(hashtagRuns(text, opened)[1]).toBe(leftOpen);
  });
});
