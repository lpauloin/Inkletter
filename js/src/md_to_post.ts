// The post output: a Markdown document rendered as a social media post,
// LinkedIn's by default — `inkletter/md_to_post.py`. One document in, one
// text out; it never publishes, never looks a mention up, and never
// truncates: a post over the ceiling throws rather than leaving cut
// mid-sentence.

import { MAX_LENGTH } from './counting.js';
import { LengthError } from './exceptions.js';
import { parseMarkdownToAst } from './md_to_ast.js';
import type { URLFactory } from './shortener.js';
import { PostCodegen, type PostRender } from './visitors/postgen.js';

export interface PostOptions {
  unicodeStyling?: boolean;
  urlFactory?: URLFactory | null;
  maxLength?: number | null;
  /** For a feed that reads a hashtag from its `#` to the next space,
   *  wherever the `#` stands, rather than as a word as LinkedIn does —
   *  TikTok, for one: what it reads as one keeps its letters, and its
   *  fragments say they are a hashtag. */
  hashtagsEndAtSpace?: boolean;
}

/** The post, what the platform counts for it, and what a feed shows of it
 *  line by line — refused by no ceiling: the caller weighs it. */
export function renderPost(markdownText: string, options: Omit<PostOptions, 'maxLength'> = {}): PostRender {
  const { unicodeStyling = false, urlFactory = null, hashtagsEndAtSpace = false } = options;
  // Composed accents, always: the platform counts a decomposed one as two
  // units and shows it as one.
  const composed = markdownText.normalize('NFC');
  // No button on a feed: a bold link stays a bold link, and reaches the
  // factory as one.
  const ast = parseMarkdownToAst(composed, { boldLinkIsButton: false, urlFactory });
  return new PostCodegen(unicodeStyling, urlFactory?.linkLength ?? null, hashtagsEndAtSpace).render(ast);
}

/** The post, refused over `maxLength` rather than cut. */
export function parseMarkdownToPost(markdownText: string, options: PostOptions = {}): string {
  const { maxLength = MAX_LENGTH } = options;
  const render = renderPost(markdownText, options);
  if (maxLength !== null && render.length > maxLength) throw new LengthError(render.length, maxLength);
  return render.text;
}
