"""A paragraph, a heading or a cell is trimmed at its edges with Python's own
`strip`, whatever set the parser trims with in its version — markdown-it-py
moved from Python's set to CommonMark's in 4.3 — so that a document reads
the same with either, and as the JavaScript twin reads it."""

import pytest

from inkletter import parse_markdown_to_html_fragment


@pytest.mark.parametrize("space", [" ", "\x85", "　", "\x1c"])
def test_a_cell_is_trimmed_of_any_space_at_its_edges(space):
    actual = parse_markdown_to_html_fragment(f"| a | b |\n|---|---|\n| {space}x{space} | {space} |")
    assert "<td>x</td><td></td>" in actual


@pytest.mark.parametrize("space", [" ", "\x85", "　"])
def test_a_paragraph_is_trimmed_of_any_space_at_its_edges(space):
    assert parse_markdown_to_html_fragment(f"{space}mot{space}") == "<p>mot</p>"


def test_a_heading_is_trimmed_of_a_no_break_space():
    assert parse_markdown_to_html_fragment("#  Titre ") == "<h1>Titre</h1>"


def test_an_entity_written_as_such_stays():
    assert parse_markdown_to_html_fragment("&nbsp;mot") == "<p> mot</p>"
