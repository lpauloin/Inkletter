// Renders the normalized tree as a post — LinkedIn's, by default —
// `inkletter/visitors/postgen.py`. The plain-text output, with a feed's
// choices, and the price: every fragment it writes carries what the
// platform will count for it, fixed when the fragment is written and summed
// by the resolver as it lays the lines out.

import {
  BlankLine,
  type CodeSpan,
  type Document,
  type Hashtag,
  type Heading,
  type Image,
  type ImageLink,
  type InlineHtml,
  type Link,
  type List,
  type ListItem,
  type LiteralText,
  type MailLink,
  type MediaObject,
  type Mention,
  type Node,
  type Annotations,
  type Table,
  type TaskListItem,
  type TelLink,
  ThematicBreak,
  type UrlLink,
} from '../ast.js';
import { type CodeBlock, CodeBlockResolver, type Line, type SegmentKind, type TextElement } from '../codeblock.js';
import { costOfLink, costOfMention, costOfText } from '../counting.js';
import { substitute } from '../lookalikes.js';
import { isSpelledBy } from '../plugins/bare_domains.js';
import { hashtagRuns, IS_SPACE } from '../plugins/hashtags.js';
import { rstrip, unquote } from '../stdlib.js';
import type { ScopeStack } from './scope.js';
import { showsText, TextCodegen } from './textgen.js';

const BULLET = '• ';
const CELL_SEPARATOR = ' — ';
const LABEL_SEPARATOR = ' : ';

// The delimiters of the mention marker, for which nothing documents an
// escape: a name carrying either goes out as plain text.
// A hashtag's sign, kept apart from the look-alikes around it.
const SIGN = /(#)/;
const MARKER_DELIMITERS = ['|', ']'];

/** A post as the platform will take it, and as a feed shows it. */
export class PostRender {
  constructor(
    /** The text that goes out. */
    readonly text: string,
    /** What the platform counts for it, in UTF-16 code units. */
    readonly length: number,
    /** Its lines, each fragment saying what the feed shows of it — a
     *  mention's name, an address as written — and what it costs. */
    readonly lines: readonly Line[],
    /** Bold, italic or strikethrough written that the feed will not show —
     *  never when look-alikes stand in. */
    readonly unrenderedFormatting: boolean,
    /** A heading written: the feed shows none, look-alikes or not. */
    readonly unrenderedHeadings: boolean,
    /** The styles written on words — `bold`, `italic`, `strikethrough` — none
     *  of which the feed has, look-alikes or not: what a warning names. */
    readonly styles: ReadonlySet<string>,
  ) {}

  /** The post as the feed shows it, on one string: what a quote of it reads
   *  like to a human — never the marker that carries a mention. */
  get shownText(): string {
    return this.lines.map((line) => line.segments.map((segment) => segment.display).join('')).join('\n');
  }
}

export class PostCodegen extends TextCodegen {
  override resolver = new CodeBlockResolver(2, 0, costOfText);

  // whether the text written last on the line left a hashtag open — kept
  // only for a feed that reads one from its `#` to the next space
  private inHashtag = false;
  // a `#` written last, on its own, that the next text may make the start
  // of a hashtag
  private sign: TextElement | null = null;

  constructor(
    private readonly unicodeStyling = false,
    private readonly linkLength: number | null = null,
    private readonly hashtagsEndAtSpace = false,
  ) {
    super(BULLET);
  }

  /** Text costs what it says, unless it is priced — a marker, an address —
   *  and shows what it says, unless it is a marker or an address the author
   *  wrote otherwise. */
  override write(text: string, cost: number | null = null, kind: SegmentKind = 'text', display: string | null = null): void {
    this.current.addText(text, true, cost, kind, display);
    if (this.hashtagsEndAtSpace) {
      // the `#` written last starts one
      if (this.sign && text && !IS_SPACE.test(Array.from(text)[0] ?? '')) this.sign.kind = 'hashtag';
      this.inHashtag = hashtagRuns(text, this.inHashtag)[1];
      this.sign = null;
    }
  }

  override line(text = ''): void {
    super.line(text);
    this.inHashtag = false;
    this.sign = null;
  }

  override closeLine(): void {
    super.closeLine();
    this.inHashtag = false;
    this.sign = null;
  }

  override renderBlock(node: Node, scope: ScopeStack): CodeBlock {
    // a block starts on a line of its own
    this.inHashtag = false;
    this.sign = null;
    return super.renderBlock(node, scope);
  }

  /** The author's words, in the look-alikes of the styles in force, when
   *  substitutes are wanted. Only words: a marker or an address never — nor,
   *  for a feed that reads a hashtag up to the next space, what it reads
   *  as one: written as is, and said to be a hashtag. */
  writeStyled(text: string, annotations: Annotations): void {
    const inForce = annotations.styles instanceof Set && annotations.styles.size ? annotations.styles : null;
    const styles = this.unicodeStyling ? inForce : null;
    if (!this.hashtagsEndAtSpace) {
      this.write(styles ? substitute(text, styles) : text);
      return;
    }
    const [found, leftOpen] = hashtagRuns(text, this.inHashtag);
    const runs: [string, boolean | null][] = found;
    const last = runs[runs.length - 1];
    if (leftOpen && last && last[1] === false && last[0].endsWith('#')) {
      // a text ending on a `#`: the sign apart, never styled, for the next
      // text to make the start of a hashtag
      runs.pop();
      const head = last[0].slice(0, -1);
      if (head) runs.push([head, false]);
      runs.push(['#', null]);
    }
    const texts = runs.map(([run]) => run);
    runs.forEach(([run, isHashtag], at) => {
      if (isHashtag === null) {
        this.write(run);
        this.sign = this.current.elements[this.current.elements.length - 1] as TextElement;
      } else if (isHashtag) {
        this.write(run, null, 'hashtag');
      } else if (!styles) {
        this.write(run);
      } else {
        this.writeAroundSigns(run, styles, texts.slice(0, at).join(''), texts.slice(at + 1).join(''));
      }
    });
  }

  /** A run in look-alikes, each `#` in it left as it is: struck, a lone sign
   *  would be read as a hashtag by a feed reading them up to the next space.
   *  `before` and `after`, the runs beside it, are read by the strike at its
   *  edges. */
  writeAroundSigns(run: string, styles: ReadonlySet<string>, before: string, after: string): void {
    let at = 0;
    for (const piece of run.split(SIGN).filter(Boolean)) {
      if (piece === '#') this.write(piece);
      else this.write(substitute(piece, styles, before + run.slice(0, at), run.slice(at + piece.length) + after));
      at += piece.length;
    }
  }

  /** The address in full, priced at the short link it will become; the feed
   *  shows it as a reader reads it, its letters decoded — as the author
   *  wrote it, when that is the same address. */
  writeLink(url: string, written: string | null = null): void {
    const readable = unquote(url);
    const display = written !== null && isSpelledBy(readable, written) ? written : readable;
    this.write(url, costOfLink(url, this.linkLength), 'link', display);
  }

  /** The post, and what the platform will count for it. */
  render(document: Document): PostRender {
    this.visit(document);
    const text = rstrip(this.resolver.resolve(this.root));
    return new PostRender(
      text,
      this.resolver.length,
      this.resolver.writtenLines,
      document.stylesWritten.size > 0 && !this.unicodeStyling,
      document.hasHeadings,
      new Set(document.stylesWritten),
    );
  }

  // --- Blocks ---

  /** An item on its marker, its blocks separated by the blank lines their
   *  author left, as a post is sent. */
  override item(node: ListItem | TaskListItem, marker: string, scope: ScopeStack): void {
    this.write(marker);
    this.current.addIndent();
    this.emitBlocks(node.children, scope);
    this.closeLine();
    this.current.addDedent();
  }

  /** The blank lines the author left before an item of a loose list: a
   *  post is sent as it was typed. */
  override blankLinesBefore(node: List, index: number): number {
    return index ? node.gaps[index - 1]! : 0;
  }

  /** Blocks separated by the blank lines their author left: the BlankLine
   *  between two blocks is the separation itself, and the lines a document
   *  opens or ends on separate nothing. */
  override emitBlocks(nodes: Node[], scope: ScopeStack): boolean {
    let written = false;
    let blank = 0;
    for (const node of nodes) {
      if (node instanceof BlankLine) {
        blank = Math.max(blank, node.lines);
        continue;
      }
      if (node instanceof ThematicBreak) {
        // a feed draws no rule: what it separates, a blank line does
        blank = Math.max(blank, 1);
        continue;
      }
      if (!written && this.lineOpen()) {
        // the first block continues a line already open — an item's marker —
        // and writes what it opens with there
        if (this.wrote(node, scope)) {
          this.closeLine();
          written = true;
          blank = 0;
        }
        continue;
      }
      const block = this.renderBlock(node, scope);
      if (!showsText(block.elements)) continue;
      if (written) for (let line = 0; line < blank; line += 1) this.line();
      this.current.addCodeblock(block);
      written = true;
      blank = 0;
    }
    return written;
  }

  /** The text on its line, and no underline. */
  override visit_Heading(node: Heading, scope: ScopeStack): void {
    this.genericVisit(node, scope);
    this.closeLine();
  }


  /** One line per row, cells joined by a dash. */
  override visit_Table(node: Table, scope: ScopeStack): void {
    const rows = [...(node.header ? [node.header.headers] : []), ...node.rows.map((row) => row.row)];
    for (const row of rows) {
      row
        .filter((cell) => cell.children.length)
        .forEach((cell, index) => {
          if (index) this.write(CELL_SEPARATOR);
          this.genericVisit(cell, scope);
        });
      this.closeLine();
    }
  }

  // --- Inline ---

  override visit_InlineHtml(node: InlineHtml): void {
    // the tags vanish — except a closing anchor, which spells out its address
    const href = node.annotations.anchor_href;
    if (typeof href === 'string' && href) {
      this.write(LABEL_SEPARATOR);
      this.writeLink(href);
    }
  }

  /** `@[<urn>|<name>]`, weighed at the name alone; a name the marker cannot
   *  carry goes out as plain text. */
  visit_Mention(node: Mention): void {
    const name = node.plainText();
    if (!name) return; // a marker naming nobody would show nothing and cost nothing
    if (MARKER_DELIMITERS.some((delimiter) => name.includes(delimiter))) {
      this.write(`@${name}`);
      return;
    }
    this.write(`@[${node.urn}|${name}]`, costOfMention(name), 'mention', name);
  }

  /** `label : url`, and the url alone when the label is one too. */
  override visit_UrlLink(node: UrlLink, scope: ScopeStack): void {
    if (!node.annotations.label_is_address) {
      this.genericVisit(node, scope);
      this.write(LABEL_SEPARATOR);
    }
    this.writeLink(node.href, node.plainText());
  }

  override visit_MailLink(node: MailLink, scope: ScopeStack): void {
    this.named(node, node.address, scope);
  }

  override visit_TelLink(node: TelLink, scope: ScopeStack): void {
    this.named(node, node.number, scope);
  }

  /** `label : target`, and the target alone when the label is it. */
  override named(node: Link, target: string, scope: ScopeStack): void {
    if (!node.annotations.label_is_address) {
      this.genericVisit(node, scope);
      this.write(LABEL_SEPARATOR);
    }
    this.write(target);
  }

  override visit_LiteralText(node: LiteralText): void {
    this.writeStyled(node.value, node.annotations);
  }

  override visit_Hashtag(node: Hashtag): void {
    // as written, whatever style is in force
    this.write(`#${node.name}`, null, 'hashtag');
  }

  override visit_CodeSpan(node: CodeSpan): void {
    this.writeStyled(node.code, node.annotations);
  }

  // --- Images are not supported: written, they stay as written ---

  override visit_Image(node: Image): void {
    this.write(`![${node.altText}](${node.url})`);
  }

  override visit_ImageLink(node: ImageLink): void {
    this.write(`[![${node.img.altText}](${node.img.url})](${node.href})`);
  }

  override visit_MediaObject(node: MediaObject, scope: ScopeStack): void {
    // the image beside its text, one blank line between them as in every
    // output, where the author put the image: before its text, or after it
    const blocks = [node.image, new BlankLine(1), ...node.children];
    this.emitBlocks(node.side === 'left' ? blocks : blocks.reverse(), scope);
  }
}
