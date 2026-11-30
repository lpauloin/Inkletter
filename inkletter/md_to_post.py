"""The post output: a Markdown document rendered as a social media post —
LinkedIn's, by default: its mention marker, its ceiling, its reading of a
hashtag, each measured on it; a feed that reads hashtags otherwise says so
(`hashtags_end_at_space`).

A third target beside the MJML/HTML mail and the plain-text alternative,
and the closest to that last one — the platform has no rich formatting, so
a post is text. What this adds is everything a feed does differently: what
a link looks like, what a mention is made of, and how long the whole thing
is in the unit the platform counts.

**One document in, one text out.** A first comment is a second document,
rendered by a second call with its own ceiling: it is written apart, it is
published apart, and it is counted apart.

It never publishes, never looks a mention up, and never truncates: a post
over the ceiling raises rather than leaving cut mid-sentence.
"""

import unicodedata

from inkletter.counting import MAX_LENGTH
from inkletter.exceptions import LengthError
from inkletter.md_to_ast import parse_markdown_to_ast
from inkletter.shortener import URLFactory
from inkletter.visitors.postgen import PostCodegen, PostRender


def render_post(
    markdown_text: str,
    unicode_styling: bool = False,
    url_factory: URLFactory | None = None,
    hashtags_end_at_space: bool = False,
) -> PostRender:
    """The post, what the platform counts for it, and what a feed shows of
    it line by line — refused by no ceiling: the caller weighs it.

    `hashtags_end_at_space`: for a feed that reads a hashtag from its `#`
    to the next space, wherever the `#` stands, rather than as a word as
    LinkedIn does — TikTok, for one: what it reads as one keeps its letters,
    and its fragments say they are a hashtag."""
    # Composed accents, always: the platform counts a decomposed one as two
    # units and shows it as one, so a text pasted from an editor that writes
    # them decomposed would pay a unit per accented letter for nothing.
    # Canonically equivalent, visually identical, and cheaper.
    markdown_text = unicodedata.normalize("NFC", markdown_text)
    # No button on a feed: a bold link stays a bold link, and reaches the
    # factory as one — `is_bold` — which is how a caller still tells the
    # call to action from a link cited in passing.
    ast = parse_markdown_to_ast(
        markdown_text,
        bold_link_is_button=False,
        url_factory=url_factory,
    )
    return PostCodegen(
        unicode_styling=unicode_styling,
        link_length=None if url_factory is None else url_factory.link_length,
        hashtags_end_at_space=hashtags_end_at_space,
    ).render(ast)


def parse_markdown_to_post(
    markdown_text: str,
    unicode_styling: bool = False,
    url_factory: URLFactory | None = None,
    max_length: int | None = MAX_LENGTH,
    hashtags_end_at_space: bool = False,
) -> str:
    """The post, refused over `max_length` rather than cut."""
    render = render_post(
        markdown_text, unicode_styling, url_factory, hashtags_end_at_space=hashtags_end_at_space
    )
    if max_length is not None and render.length > max_length:
        raise LengthError(render.length, max_length)
    return render.text
