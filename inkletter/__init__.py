"""Inkletter: Markdown to responsive MJML/HTML emails, social media posts
(LinkedIn's by default) and HTML fragments."""

from importlib.metadata import PackageNotFoundError, version

from inkletter.ast import runs_something
from inkletter.escaping import escape_markdown
from inkletter.exceptions import LengthError, MarkupError, ThemeError
from inkletter.md_to_html import parse_markdown_to_html, parse_mjml_to_html
from inkletter.md_to_html_fragment import parse_markdown_to_html_fragment
from inkletter.md_to_mjml import parse_markdown_to_mjml
from inkletter.md_to_post import parse_markdown_to_post, render_post
from inkletter.md_to_text import parse_markdown_to_text
from inkletter.shortener import BitlyShortener, URLFactory
from inkletter.theme import THEMES, Theme
from inkletter.visitors.postgen import PostRender

try:
    __version__: str = version("inkletter")
except PackageNotFoundError:  # not installed (e.g. sources on sys.path)
    __version__ = "0.0.0"

__all__ = [
    "escape_markdown",
    "parse_markdown_to_mjml",
    "parse_markdown_to_html",
    "parse_markdown_to_html_fragment",
    "parse_markdown_to_text",
    "parse_markdown_to_post",
    "render_post",
    "runs_something",
    "PostRender",
    "parse_mjml_to_html",
    "Theme",
    "ThemeError",
    "LengthError",
    "MarkupError",
    "THEMES",
    "URLFactory",
    "BitlyShortener",
    "__version__",
]
