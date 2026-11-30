"""Renders the normalized AST as a post — LinkedIn's, by default.

The plain-text output, with a feed's choices: the platform has no
formatting, no columns, no buttons — the tree is built without any — and
draws no rule, which becomes the blank line between two blocks. Every
line comes from the same machinery as the mail's text alternative; what
differs is written here, and nothing else.

What this output adds is the **price**: every fragment it writes carries
what the platform will count for it. Almost every fragment costs its own
characters, measured in the platform's unit; a mention's marker costs the
name it displays, and an address on its way to a shortener costs the
short link it will become. The price is fixed when the fragment is
written, and the resolver that lays the lines out sums it as it goes.

Images are not supported — a post carries its visual beside the text,
never inside it — so one written in the document stays as it was written.
The tree arrives trimmed (`Trimmer`, a pass of `parse_markdown_to_ast`):
whatever is laid out on one line — a label, a name, a cell — already is.
"""

import re
from dataclasses import dataclass
from urllib.parse import unquote

from inkletter.ast import *
from inkletter.codeblock import CodeBlockResolver, Line
from inkletter.counting import cost_of_link, cost_of_mention, cost_of_text
from inkletter.lookalikes import substitute
from inkletter.plugins.bare_domains import is_spelled_by
from inkletter.plugins.hashtags import hashtag_runs
from inkletter.visitors.textgen import TextCodegen, shows_text

BULLET = "• "
CELL_SEPARATOR = " — "
LABEL_SEPARATOR = " : "

# The delimiters of the mention marker, for which nothing documents an
# escape. A display name carrying either cannot be expressed as a mention
# at all, and goes out as plain text rather than as a marker cut in half.
MARKER_DELIMITERS = ("|", "]")
# A hashtag's sign, kept apart from the look-alikes around it.
SIGN = re.compile(r"(#)")


@dataclass(frozen=True)
class PostRender:
    """A post as the platform will take it, and as a feed shows it."""

    # the text that goes out
    text: str
    # what the platform counts for it
    length: int
    # its lines, each fragment saying what the feed shows of it — a
    # mention's name, an address as written — and what it costs
    lines: tuple[Line, ...]
    # bold, italic or strikethrough written that the feed will not show —
    # never when look-alikes stand in
    unrendered_formatting: bool
    # the styles written on words — `bold`, `italic`, `strikethrough` — none
    # of which the feed has, look-alikes or not: what a warning names
    styles: frozenset[str]
    # a heading written: the feed shows none, look-alikes or not
    unrendered_headings: bool

    @property
    def shown_text(self):
        """The post as the feed shows it, on one string: what a quote of it
        reads like to a human — never the marker that carries a mention."""
        return "\n".join(
            "".join(segment.display for segment in line.segments) for line in self.lines
        )


class PostCodegen(TextCodegen):
    def __init__(self, *, unicode_styling=False, link_length=None, hashtags_end_at_space=False):
        super().__init__(bullet=BULLET)
        self.resolver = CodeBlockResolver(measure=cost_of_text)
        self.unicode_styling = unicode_styling
        self.link_length = link_length
        # a feed that reads a hashtag from its `#` to the next space, and
        # whether the text written last on the line left one open — kept
        # only for such a feed
        self.hashtags_end_at_space = hashtags_end_at_space
        self.in_hashtag = False
        # a `#` written last, on its own, that the next text may make the
        # start of a hashtag
        self.sign = None

    def write(self, text, cost=None, kind="text", display=None):
        """Text costs what it says, unless it is priced — a marker, an
        address — and shows what it says, unless it is a marker or an
        address the author wrote otherwise."""
        self.current.add_text(text, cost=cost, kind=kind, display=display)
        if self.hashtags_end_at_space:
            if self.sign is not None and text[:1] and not text[0].isspace():
                self.sign.kind = "hashtag"  # the `#` written last starts one
            self.in_hashtag = hashtag_runs(text, self.in_hashtag)[1]
            self.sign = None

    def line(self, text=""):
        super().line(text)
        self.in_hashtag, self.sign = False, None

    def close_line(self):
        super().close_line()
        self.in_hashtag, self.sign = False, None

    def render_block(self, node, scope):
        # a block starts on a line of its own
        self.in_hashtag, self.sign = False, None
        return super().render_block(node, scope)

    def write_styled(self, text, annotations):
        """The author's words, in the look-alikes of the styles the
        annotation says are in force around them, when substitutes are
        wanted. Only words: a marker or an address is never styled, or it
        would stop resolving — nor, for a feed that reads a hashtag up to
        the next space, what it reads as one: written as is, and said to
        be a hashtag, whatever the parser made of it."""
        styles = annotations.get("styles") if self.unicode_styling else None
        if not self.hashtags_end_at_space:
            self.write(substitute(text, styles) if styles else text)
            return
        runs, left_open = hashtag_runs(text, self.in_hashtag)
        if left_open and runs and runs[-1][1] is False and runs[-1][0].endswith("#"):
            # a text ending on a `#`: the sign apart, never styled, for the
            # next text to make the start of a hashtag
            head = runs.pop()[0][:-1]
            if head:
                runs.append((head, False))
            runs.append(("#", None))
        texts = [run for run, _ in runs]
        for at, (run, is_hashtag) in enumerate(runs):
            if is_hashtag is None:
                self.write(run)
                self.sign = self.current.elements[-1]
            elif is_hashtag:
                self.write(run, kind="hashtag")
            elif not styles:
                self.write(run)
            else:
                self.write_around_signs(run, styles, "".join(texts[:at]), "".join(texts[at + 1 :]))

    def write_around_signs(self, run, styles, before, after):
        """A run in look-alikes, each `#` in it left as it is: struck, a lone
        sign would be read as a hashtag by a feed reading them up to the
        next space. `before` and `after`, the runs beside it, are read by
        the strike at its edges."""
        at = 0
        for piece in filter(None, SIGN.split(run)):
            if piece == "#":
                self.write(piece)
            else:
                self.write(
                    substitute(piece, styles, before + run[:at], run[at + len(piece) :] + after)
                )
            at += len(piece)

    def write_link(self, url, written=None):
        """The address in full — readable, and the one thing an author can
        check — priced at the short link it will become, when the factory
        says what width it produces. The feed shows it as a reader reads
        it, its letters decoded: as the author wrote it, when that is the
        same address (`exemple.com`)."""
        readable = unquote(url)
        display = written if written is not None and is_spelled_by(readable, written) else readable
        self.write(url, cost_of_link(url, self.link_length), "link", display)

    def render(self, document):
        """The post, and what the platform will count for it. Trailing
        whitespace goes, as the platform trims it before it counts."""
        self.visit(document)
        text = self.resolver.resolve(self.root).rstrip()
        styles = document.annotations["styles_written"]
        return PostRender(
            text=text,
            length=self.resolver.length,
            lines=tuple(self.resolver.written_lines),
            unrendered_formatting=bool(styles) and not self.unicode_styling,
            unrendered_headings=document.annotations["has_headings"],
            styles=styles,
        )

    # --- Blocks ---

    def item(self, node, marker, scope):
        """An item on its marker, its blocks separated by the blank lines
        their author left, as a post is sent."""
        self.write(marker)
        self.current.add_indent()
        self.emit_blocks(node.children, scope)
        self.close_line()
        self.current.add_dedent()

    def blank_lines_before(self, node, index):
        """The blank lines the author left before an item of a loose list:
        a post is sent as it was typed."""
        return node.gaps[index - 1] if index else 0

    def emit_blocks(self, nodes, scope):
        """Blocks separated by the blank lines their author left.

        Every other output draws one line between two blocks, which is all
        a document means by a run of them. A post is sent as it was typed,
        so the run says how many: the `BlankLine` between two blocks is the
        separation itself, never a block of its own, and the lines a
        document opens or ends on separate nothing — the platform trims
        them before counting.
        """
        written = False
        blank = 0
        for node in nodes:
            if isinstance(node, BlankLine):
                blank = max(blank, node.lines)
                continue
            if isinstance(node, ThematicBreak):
                # a feed draws no rule: what it separates, a blank line does
                blank = max(blank, 1)
                continue
            if not written and self.line_open():
                # the first block continues a line already open — an item's
                # marker — and writes what it opens with there
                if self.wrote(node, scope):
                    self.close_line()
                    written, blank = True, 0
                continue
            block = self.render_block(node, scope)
            if not shows_text(block.elements):
                continue
            if written:
                for _ in range(blank):
                    self.line()
            self.current.add_codeblock(block)
            written, blank = True, 0
        return written

    def visit_Heading(self, node, scope):
        """The text on its line, and no underline: a row of equals signs is
        a convention of plain-text mail, not of a feed — which shows no
        heading at all."""
        self.generic_visit(node, scope)
        self.close_line()

    def visit_Table(self, node, scope):
        """One line per row, cells joined by a dash: a proportional font
        undoes any alignment, so padded columns would arrive ragged."""
        rows = ([node.header.headers] if node.header else []) + [row.row for row in node.rows]
        for row in rows:
            for index, cell in enumerate(cell for cell in row if cell.children):
                if index:
                    self.write(CELL_SEPARATOR)
                self.generic_visit(cell, scope)
            self.close_line()

    # --- Inline ---

    def visit_InlineHtml(self, node, scope):
        # the tags vanish, the surrounding text remains — except a closing
        # anchor, which spells out the address its opening tag carried,
        # exactly as a Markdown link does
        href = node.annotations.get("anchor_href")
        if href:
            self.write(LABEL_SEPARATOR)
            self.write_link(href)

    def visit_Mention(self, node, scope):
        """`@[<urn>|<name>]`, the one form a publishing API resolves into a
        real mention. The name is the author's, its letters and case kept; the
        marker is the API's, and the platform weighs the name alone. A
        name the marker cannot carry goes out as plain text."""
        name = node.plain_text()
        if not name:
            return  # a marker naming nobody would show nothing and cost nothing
        if any(delimiter in name for delimiter in MARKER_DELIMITERS):
            return self.write(f"@{name}")
        self.write(f"@[{node.urn}|{name}]", cost_of_mention(name), "mention", name)

    def visit_UrlLink(self, node, scope):
        """`label : url`, and the url alone when the label is one too — a
        bare address the author typed, which the parser encapsulates and a
        factory may have shortened, so that the two halves differ. No angle
        brackets either: a feed shows them, it does not read them."""
        if not node.annotations["label_is_address"]:
            self.generic_visit(node, scope)
            self.write(LABEL_SEPARATOR)
        self.write_link(node.href, node.plain_text())

    def visit_MailLink(self, node, scope):
        self.named(node, node.address, scope)

    def visit_TelLink(self, node, scope):
        self.named(node, node.number, scope)

    def named(self, node, target, scope):
        """`label : target`, and the target alone when the label is it, or
        the whole `mailto:`/`tel:` the parser wrote for a bare one — a feed
        dials nothing and drafts nothing, so what it shows is the address
        or the number, as words."""
        if not node.annotations["label_is_address"]:
            self.generic_visit(node, scope)
            self.write(LABEL_SEPARATOR)
        self.write(target)

    def visit_LiteralText(self, node, scope):
        self.write_styled(node.value, node.annotations)

    def visit_Hashtag(self, node, scope):
        # As written, whatever style is in force: in look-alikes it would be
        # another tag than the author's.
        self.write(f"#{node.name}", kind="hashtag")

    def visit_CodeSpan(self, node, scope):
        self.write_styled(node.code, node.annotations)

    # --- Images are not supported: written, they stay as written ---

    def visit_Image(self, node, scope):
        self.write(f"![{node.alt_text}]({node.url})")

    def visit_ImageLink(self, node, scope):
        self.write(f"[![{node.img.alt_text}]({node.img.url})]({node.href})")

    def visit_MediaObject(self, node, scope):
        # the image beside its text, one blank line between them as in
        # every output
        blocks = [node.image, BlankLine(1), *node.children]
        # where the author put the image: before its text, or after it
        self.emit_blocks(blocks if node.side == "left" else blocks[::-1], scope)
