"""The public API as a caller writes it, checked by `mypy --strict` (the CI
runs it): the `py.typed` marker promises a typed package, and this holds the
promise. Never run, only read."""

from inkletter import (
    THEMES,
    BitlyShortener,
    LengthError,
    PostRender,
    Theme,
    URLFactory,
    __version__,
    escape_markdown,
    parse_markdown_to_html,
    parse_markdown_to_html_fragment,
    parse_markdown_to_mjml,
    parse_markdown_to_post,
    parse_markdown_to_text,
    parse_mjml_to_html,
    render_post,
    runs_something,
)
from inkletter.lookalikes import strike, substitute
from inkletter.plugins.hashtags import hashtag_runs


class Tagging(URLFactory):
    link_length = 26

    def rewrite_link(self, url: str, is_button: bool = False, is_bold: bool = False) -> str:
        return f"{url}?button={is_button}&bold={is_bold}"


def every_output(markdown: str) -> list[str]:
    theme: Theme = Theme.named("dark")
    dark: Theme = THEMES["dark"]
    mjml: str = parse_markdown_to_mjml(markdown, theme=theme, url_factory=Tagging(), lang="en")
    return [
        mjml,
        parse_mjml_to_html(mjml),
        parse_markdown_to_html(markdown, theme=dark, lang="fr"),
        parse_markdown_to_html_fragment(markdown, link_attributes=False),
        parse_markdown_to_text(markdown, bold_link_is_button=False),
        parse_markdown_to_post(markdown, unicode_styling=True, max_length=None),
        parse_markdown_to_post(markdown, unicode_styling=True, hashtags_end_at_space=True),
        escape_markdown(42),
        Theme.from_dict({"links": {"color": "#0a66c2"}}).to_css(),
        BitlyShortener("token").rewrite_image("https://exemple.fr/a.png"),
        __version__,
    ]


def entity_of(urn: str) -> dict[str, str] | None:
    return {"data-entity-urn": urn} if urn.startswith("urn:li:organization:") else None


def what_an_editor_reads(markdown: str) -> list[str]:
    return [
        parse_markdown_to_html_fragment(
            markdown,
            images=True,
            mentions=entity_of,
            unicode_strike=True,
            task_paragraphs=True,
            heading_offset=-1,
        ),
        parse_markdown_to_mjml(markdown, heading_offset=1),
        parse_markdown_to_html(markdown, heading_offset=1),
        parse_markdown_to_text(markdown, heading_offset=1),
        strike("mot", before="un ", after=" ici"),
        substitute("mot", {"bold", "strikethrough"}),
        substitute("mot", {"strikethrough"}, before="un ", after=" ici"),
    ]


def the_runs_of_a_feed_reading_hashtags_to_the_space(text: str) -> list[str]:
    runs, _ = hashtag_runs(text, opened=False)
    return [run for run, is_hashtag in runs if is_hashtag]


def what_the_feed_shows(markdown: str) -> tuple[str, int, bool, bool, frozenset[str], list[str]]:
    render: PostRender = render_post(markdown, url_factory=Tagging())
    kinds = [segment.kind for line in render.lines for segment in line.segments]
    return (
        render.shown_text,
        render.length,
        render.unrendered_formatting,
        render.unrendered_headings,
        render.styles,
        kinds,
    )


def what_a_link_bar_refuses(address: str) -> bool:
    linked: bool = not runs_something(address)
    return linked


def what_a_refusal_says(markdown: str) -> int:
    try:
        parse_markdown_to_post(markdown, max_length=10)
    except LengthError as refusal:
        return refusal.length - refusal.limit
    return 0
