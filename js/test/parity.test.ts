// The scenarios `scripts/parity.py` wrote with the Python package: every
// document its suite renders, and those of `parity/documents.json`. The
// JavaScript package must fall on the same characters — the post and its
// count, the fragment, the MJML — or on the same refusal.

import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'vitest';
import {
  parseMarkdownToHtmlFragment,
  parseMarkdownToMjml,
  renderPost,
  Theme,
  type ThemeMapping,
  URLFactory,
} from '../src/index.js';

interface Case {
  name: string;
  source: string;
  unicode_styling?: boolean;
  hashtags_end_at_space?: boolean;
  link_length?: number;
  factory?: 'marking';
  bold_link_is_button?: boolean;
  link_attributes?: boolean;
  images?: boolean;
  heading_offset?: number;
  mentions?: string;
  unicode_strike?: boolean;
  task_paragraphs?: boolean;
  theme?: ThemeMapping;
  lang?: string;
  expected?: string;
  length?: number;
  lines?: [string, number, [string, string, number][]][];
  unrendered_formatting?: boolean;
  unrendered_headings?: boolean;
  styles?: string[];
  error?: string;
  message?: string;
}

class Width extends URLFactory {
  constructor(linkLength: number) {
    super();
    this.linkLength = linkLength;
  }
}

class Marking extends URLFactory {
  override rewriteLink(url: string, isButton: boolean, isBold: boolean): string {
    return `${url}#${isButton ? 'button' : isBold ? 'bold' : 'link'}`;
  }

  override rewriteImage(url: string): string {
    return `img:${url}`;
  }
}

/** The attributes a mention is given, by the last part of its URN: what the
 *  fragment must refuse, on both sides alike — a number among them, as a
 *  caller's function may return one whatever its type says. */
const HOSTILE = new Map<string, Record<string, string>>([
  ['empty', {}],
  ['script', { href: '  JaVa\tScRiPt:alert(1)' }],
  ['upper', { HREF: 'javascript:alert(1)' }],
  ['handler', { href: 'https://exemple.fr', onclick: 'alert(1)' }],
  ['name', { 'x onmouseover=alert(1) y': '1' }],
  ['colon', { 'xlink:href': 'https://exemple.fr' }],
  ['source', { src: 'data:text/html,<script>alert(1)</script>' }],
  ['twice', { href: 'https://exemple.fr', HREF: 'https://exemple.fr' }],
  ['number', { 'data-n': 3 } as unknown as Record<string, string>],
  ['cased', { 'Data-Entity': 'a"b<c>' }],
]);

/** The attributes any mention of a case is written with, on both sides: the
 *  URN tagged — none for one ending in `0`, written `@name`, and those of
 *  `HOSTILE` for one ending in its key. */
function tagging(urn: string): Record<string, string> | null {
  if (urn.endsWith('0')) return null;
  return HOSTILE.get(urn.split(':').pop() ?? '') ?? { 'data-entity': `tag:${urn}` };
}

function factoryOf(scenario: Case): URLFactory | null {
  if (scenario.factory === 'marking') return new Marking();
  if (scenario.link_length !== undefined) return new Width(scenario.link_length);
  return null;
}

function casesOf(output: string): Case[] {
  const url = new URL(`../../parity/${output}.json`, import.meta.url);
  return (JSON.parse(readFileSync(url, 'utf8')) as { cases: Case[] }).cases;
}

/** What a render says, in the shape the scenario wrote it. */
function answered(render: () => Partial<Case>): Partial<Case> {
  try {
    return render();
  } catch (refusal) {
    if (refusal instanceof Error && ['LengthError', 'MarkupError', 'ThemeError', 'TypeError'].includes(refusal.name)) {
      return { error: refusal.name, message: refusal.message };
    }
    throw refusal;
  }
}

function expectedOf(scenario: Case): Partial<Case> {
  const { error, message, expected, length, lines, unrendered_formatting, unrendered_headings, styles } = scenario;
  if (error !== undefined) return { error, message };
  if (length === undefined) return { expected };
  return { expected, length, lines, unrendered_formatting, unrendered_headings, styles };
}

const options = (scenario: Case) => ({
  boldLinkIsButton: scenario.bold_link_is_button ?? true,
  linkAttributes: scenario.link_attributes ?? true,
  urlFactory: factoryOf(scenario),
});

describe('the post: the same text, the same count, the same lines', () => {
  test.each(casesOf('post').map((scenario) => [scenario.name, scenario] as const))('%s', (_, scenario) => {
    const found = answered(() => {
      const render = renderPost(scenario.source, {
        unicodeStyling: scenario.unicode_styling ?? false,
        urlFactory: factoryOf(scenario),
        hashtagsEndAtSpace: scenario.hashtags_end_at_space ?? false,
      });
      return {
        expected: render.text,
        length: render.length,
        lines: render.lines.map((line): [string, number, [string, string, number][]] => [
          line.text,
          line.cost,
          line.segments.map((segment): [string, string, number] => [segment.kind, segment.display, segment.cost]),
        ]),
        unrendered_formatting: render.unrenderedFormatting,
        unrendered_headings: render.unrenderedHeadings,
        styles: [...render.styles].sort(),
      };
    });
    expect(found).toEqual(expectedOf(scenario));
  });
});

describe('the HTML fragment: the same characters', () => {
  test.each(casesOf('html_fragment').map((scenario) => [scenario.name, scenario] as const))('%s', (_, scenario) => {
    const found = answered(() => ({
      expected: parseMarkdownToHtmlFragment(scenario.source, {
        ...options(scenario),
        images: scenario.images ?? false,
        mentions: scenario.mentions ? tagging : null,
        unicodeStrike: scenario.unicode_strike ?? false,
        taskParagraphs: scenario.task_paragraphs ?? false,
        headingOffset: scenario.heading_offset ?? 0,
      }),
    }));
    expect(found).toEqual(expectedOf(scenario));
  });
});

describe('the MJML: the same characters', () => {
  test.each(casesOf('mjml').map((scenario) => [scenario.name, scenario] as const))('%s', (_, scenario) => {
    const found = answered(() => ({
      expected: parseMarkdownToMjml(scenario.source, {
        ...options(scenario),
        theme: scenario.theme ? Theme.fromDict(scenario.theme) : null,
        lang: scenario.lang ?? null,
        headingOffset: scenario.heading_offset ?? 0,
      }),
    }));
    expect(found).toEqual(expectedOf(scenario));
  });
});

test('a divergence introduced on purpose fails — the comparison is not vacuous', () => {
  const scenario = casesOf('html_fragment').find((found) => found.expected !== undefined);
  if (!scenario?.expected) throw new Error('no fragment scenario');
  expect(parseMarkdownToHtmlFragment(scenario.source, options(scenario))).not.toEqual(`${scenario.expected} `);
});
