// `#tag`, read as a hashtag before any mark inside it —
// `inkletter/plugins/hashtags.py`.

import type { MarkdownIt, StateInline } from 'markdown-it';
import { SPACE, WORD } from '../stdlib.js';

// A hashtag as LinkedIn reads one — measured in its own composer, laid out
// in `inkletter/plugins/hashtags.py`: `#`, then letters, digits or
// underscores, not after an ASCII letter or digit, `_`, `&` or `/`.
const PATTERN = `(?<![A-Za-z0-9_&/])#[${WORD}]+`;
/** A hashtag, for an application to search a text with. */
export const HASHTAG = new RegExp(PATTERN, 'u');
// read where the inline rule stands
const HASHTAG_HERE = new RegExp(PATTERN, 'uy');

// A hashtag read up to the next space, laid out in
// `inkletter/plugins/hashtags.py`: from its `#` to the next space, whatever
// stands in between, and wherever the `#` stands. A post written for such a
// feed asks for it (`hashtagsEndAtSpace`): nothing in such a run takes a
// look-alike.
const HASHTAG_TO_SPACE = new RegExp(`#[^${SPACE}]+`, 'gu');
const UP_TO_SPACE_HERE = new RegExp(`[^${SPACE}]+`, 'uy');
/** One whitespace character, as Python's `str.isspace()` reads it. */
export const IS_SPACE = new RegExp(`^[${SPACE}]$`, 'u');

/** `text` cut as a feed reading a hashtag up to the next space cuts it:
 *  `[run, isHashtag]` pairs in their order, and whether the text ends inside
 *  a hashtag. `opened` says whether it begins inside one — the text written
 *  before it on the line left a `#` with no space after it. A text ending on
 *  its `#` leaves it open, the `#` itself plain. */
export function hashtagRuns(text: string, opened = false): [[string, boolean][], boolean] {
  const runs: [string, boolean][] = [];
  let at = 0;
  if (opened) {
    UP_TO_SPACE_HERE.lastIndex = 0;
    const head = UP_TO_SPACE_HERE.exec(text);
    if (head) {
      runs.push([head[0], true]);
      at = UP_TO_SPACE_HERE.lastIndex;
    }
  }
  HASHTAG_TO_SPACE.lastIndex = at;
  for (let match = HASHTAG_TO_SPACE.exec(text); match; match = HASHTAG_TO_SPACE.exec(text)) {
    if (match.index > at) runs.push([text.slice(at, match.index), false]);
    runs.push([match[0], true]);
    at = HASHTAG_TO_SPACE.lastIndex;
  }
  if (at < text.length) runs.push([text.slice(at), false]);
  // the word the text ends on, after its last space
  let start = text.length;
  while (start && !IS_SPACE.test(text[start - 1] ?? '')) start -= 1;
  return [runs, text.slice(start).includes('#') || (opened && start === 0)];
}

function hashtag(state: StateInline, silent: boolean): boolean {
  if (state.src[state.pos] !== '#') return false;
  HASHTAG_HERE.lastIndex = state.pos;
  const match = HASHTAG_HERE.exec(state.src);
  if (!match) return false;
  if (!silent) {
    const token = state.push('hashtag', '', 0);
    token.meta = { name: match[0].slice(1) };
  }
  state.pos = HASHTAG_HERE.lastIndex;
  return true;
}

export function hashtagPlugin(md: MarkdownIt): void {
  md.inline.ruler.before('emphasis', 'hashtag', hashtag);
}
