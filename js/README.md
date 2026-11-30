# inkletter

**Write once in Markdown, render it where it goes** — in JavaScript.

One Markdown document becomes what each destination takes: a **social
media post** (LinkedIn's rules by default), an **HTML fragment** safe to set
in any page, or a responsive, themeable **email** (MJML, then HTML). This is
the JavaScript twin of the [Python package](https://github.com/lpauloin/Inkletter):
every output comes out character for character as it comes out of Python.

```bash
npm install inkletter
```

ES modules only, typed (`.d.ts` included), Node 20+ or any bundler. One
dependency, `markdown-it`; the email's HTML needs two more, installed only
if you compile it ([below](#an-email)).

## Three uses

| Use | Call | What you get |
|---|---|---|
| [A social media post](#a-social-media-post) | `renderPost`, `parseMarkdownToPost` | the text that goes out, what the platform counts for it, its lines for a preview |
| [An HTML fragment](#an-html-fragment) | `parseMarkdownToHtmlFragment` | the inside of a page, escaped, unstyled |
| [An email](#an-email) | `parseMarkdownToMjml`, `parseMarkdownToHtml` | responsive MJML, then compiled HTML, themed |

## A social media post

```js
import { renderPost } from 'inkletter';

const render = renderPost('Merci à [Acme](urn:li:organization:12345678) !');
render.text; // 'Merci à @[urn:li:organization:12345678|Acme] !' — what goes out
render.length; // 14 — what the platform counts: a mention weighs its name
render.shownText; // 'Merci à Acme !' — what the feed shows
render.lines[0].segments;
// [{ kind: 'text', display: 'Merci à ', cost: 8 },
//  { kind: 'mention', display: 'Acme', cost: 4 },
//  { kind: 'text', display: ' !', cost: 2 }]
```

`renderPost(markdown, options)` refuses nothing: it gives the post, its
length in the platform's unit (UTF-16), its lines segment by segment — what
each is (`text`, `mention`, `hashtag`, `link`), what the feed shows of it,
what it costs — and `unrenderedFormatting`, `unrenderedHeadings`, `styles`
for an editor to warn about what the feed will not show.
`parseMarkdownToPost(markdown, options)` gives the text alone, and throws a
`LengthError` over the ceiling rather than cutting the post mid-sentence:

```js
import { LengthError, parseMarkdownToPost } from 'inkletter';

try {
  parseMarkdownToPost(markdown, { maxLength: 3000 });
} catch (error) {
  if (error instanceof LengthError) error.length; // what was counted, beside error.limit
}
```

| Option | Default | What it does |
|---|---|---|
| `unicodeStyling` | `false` | bold, italic and strikethrough as Unicode look-alikes rather than dropped — never on a mention, an address or a hashtag |
| `urlFactory` | `null` | every address through your [URL factory](#url-factories); one with a fixed `linkLength` prices each link at that width |
| `hashtagsEndAtSpace` | `false` | for a feed that reads a hashtag from its `#` to the next space (TikTok, for one) rather than as a word: what it reads as a hashtag keeps its letters and is a `hashtag` segment |
| `maxLength` | `4000` | the ceiling of `parseMarkdownToPost`; `null` never refuses |

```js
renderPost('**Vu C#x**', { unicodeStyling: true, hashtagsEndAtSpace: true }).text; // '𝗩𝘂 𝗖#x'
parseMarkdownToPost('**Un mot** en #gras', { unicodeStyling: true }); // '𝗨𝗻 𝗺𝗼𝘁 en #gras'
```

A mention is a link whose target is the URN, and goes out in the one form a
publishing API resolves; a link is `label : url`; a list is bulleted with
`•`; a table is one line per row. The Python package's README lays out
[every choice the post makes](https://github.com/lpauloin/Inkletter#social-media-posts),
and they are the same here.

## An HTML fragment

```js
import { parseMarkdownToHtmlFragment } from 'inkletter';

parseMarkdownToHtmlFragment('Un *mot*.'); // '<p>Un <em>mot</em>.</p>'
```

The inside of a page rather than a whole email — a note in a report, a
comment on a screen. No theme applies: the page styles it. It is safe to set
in a page that trusts nothing the author typed: every text is escaped, raw
HTML dropped, a link that runs something written as its label, and an image
is its alternative text unless you ask for pictures.

| Option | Default | What it does |
|---|---|---|
| `images` | `false` | pictures with a web address, or carried inside the page, drawn as `<img>` and `<figure>` |
| `mentions` | `null` | a function giving each mention's anchor attributes by its URN; checked before anything is written, `@name` when refused or empty |
| `unicodeStrike` | `false` | strikethrough as its Unicode look-alike rather than `<s>` |
| `taskParagraphs` | `false` | a list of tasks as a paragraph per item |
| `headingOffset` | `0` | every heading's level moved, held between 1 and 6 |
| `boldLinkIsButton`, `linkAttributes`, `urlFactory` | | as for the email |

```js
parseMarkdownToHtmlFragment('![Plan](https://exemple.fr/plan.png)', { images: true });
// '<figure><img src="https://exemple.fr/plan.png" alt="Plan"></figure>'

parseMarkdownToHtmlFragment('Merci [Acme](urn:li:organization:1) !', {
  mentions: (urn) => ({ href: `https://exemple.fr/${urn.split(':').pop()}` }),
});
// '<p>Merci <a href="https://exemple.fr/1">Acme</a> !</p>'

parseMarkdownToHtmlFragment('## Section', { headingOffset: -1 }); // '<h1>Section</h1>'
```

## An email

```js
import { parseMarkdownToHtml, parseMarkdownToMjml, Theme } from 'inkletter';

const mjml = parseMarkdownToMjml('# Bonjour', { theme: Theme.named('dark'), lang: 'fr' });
const html = await parseMarkdownToHtml('# Bonjour', { theme: Theme.named('dark'), lang: 'fr' });
```

`parseMarkdownToMjml` gives the email as MJML, its layout read from plain
Markdown: side-by-side image rows, an image beside its text, a button from
a lone bold link. `parseMarkdownToHtml` compiles it with MJML's own browser
build, loaded only when called: install `mjml-browser` and `cheerio` beside
this package (optional peer dependencies). Its HTML is MJML's, where Python
compiles with MRML — the MJML going in is the same. `parseMjmlToHtml`
compiles MJML you already have.

| Option | Default | What it does |
|---|---|---|
| `theme` | the default theme | `Theme.named(name)` for a preset (`THEMES`: `blue`, `crystal`, `dark`, `default`, `green`, `red`, `yellow`), or `Theme.fromDict(mapping)` with the keys of a theme file |
| `lang` | none | the language the email is written in, on `<mjml>` then `<html>` |
| `headingOffset` | `0` | every heading's level moved, held between 1 and 6 |
| `boldLinkIsButton` | `true` | a lone bold link as a button; `false` keeps it a link |
| `linkAttributes` | `true` | `{width=96px}` after an image read as its size |
| `urlFactory` | `null` | every address through your [URL factory](#url-factories) |

The themes, their sections and keys, and the layout rules are documented in
the Python package's README:
[theming](https://github.com/lpauloin/Inkletter#theming),
[layout](https://github.com/lpauloin/Inkletter#layout).

## Shared by every output

### URL factories

Subclass `URLFactory` and override what concerns you: `rewriteLink(url,
isButton, isBold)` for click URLs, `rewriteImage(url)` for image sources,
`linkLength` when every link you produce has the same width (the post counts
links at it). A target that names something rather than locating it — a
URN, a `mailto:`, a `tel:` — never reaches the factory.

```js
import { URLFactory, parseMarkdownToHtmlFragment } from 'inkletter';

class UTMTagger extends URLFactory {
  rewriteLink(url, isButton) {
    return `${url}?utm_medium=${isButton ? 'cta' : 'email'}`;
  }
}

parseMarkdownToHtmlFragment('[site](https://exemple.fr)', { urlFactory: new UTMTagger() });
// '<p><a href="https://exemple.fr?utm_medium=email">site</a></p>'
```

### Helpers

| Export | What it is |
|---|---|
| `escapeMarkdown(value)` | a value that is not yours, made literal before it enters a document: `[clic](https://evil.tld)` stays text |
| `runsSomething(target)` | whether a link target runs something (`javascript:`, `vbscript:`, `file:`, `data:` but an image's) — never a link in any output |
| `HASHTAG`, `hashtagRuns(text, opened)` | a hashtag as LinkedIn reads one (a regular expression); a text cut as a feed reading hashtags up to the next space cuts it |
| `BARE_DOMAIN`, `isBareDomain`, `isSpelledBy`, `EXTENSIONS` | how a domain written without a scheme is read as a link |
| `MAX_LENGTH` | the post's default ceiling, 4000 |
| `LengthError`, `MarkupError`, `ThemeError` | what the outputs throw |
| `parseMarkdownToAst`, `NodeVisitor`, `ast` | the tree every output is built from, for an output of your own |

## The same characters as Python

The Python package renders every document of its test suite, and a shared
set of documents, and writes the answers down; this package's tests render
each one and want the same characters — the post with its count and its
lines, the fragment, the MJML — or the same refusal. A change to an output
lands in both packages, or in neither.

## License

MIT. See the [changelog](https://github.com/lpauloin/Inkletter/blob/master/CHANGELOG.md)
for what each version changed.
