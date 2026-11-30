"""A feed that reads a hashtag from its `#` to the next space, wherever the
`#` stands — TikTok, for one — rather than as a word, as LinkedIn does.

With `hashtags_end_at_space`, what such a feed reads as a hashtag never
takes a look-alike — a bold `#gras` would be another tag than the author's,
one nobody follows — and its fragments say they are a hashtag, for a
preview to draw them as the feed will. Without it, nothing changes: the
other tests of this directory pin LinkedIn's reading.
"""

import pytest

from inkletter import render_post
from inkletter.codeblock import Segment
from inkletter.md_to_post import parse_markdown_to_post
from inkletter.plugins.hashtags import hashtag_runs

BOLD_LOWER, BOLD_UPPER = 0x1D5EE, 0x1D5D4


def bold(text):
    """`text` in sans-serif bold look-alikes, built from the code points."""
    return "".join(
        chr(BOLD_LOWER + ord(c) - ord("a"))
        if "a" <= c <= "z"
        else chr(BOLD_UPPER + ord(c) - ord("A"))
        if "A" <= c <= "Z"
        else c
        for c in text
    )


def to_space(markdown_text, **options):
    return parse_markdown_to_post(markdown_text, hashtags_end_at_space=True, **options)


def segments(markdown_text, **options):
    render = render_post(markdown_text, hashtags_end_at_space=True, **options)
    return [list(line.segments) for line in render.lines]


# --- The runs such a feed reads ---


@pytest.mark.parametrize(
    ("text", "runs"),
    [
        ("C#x", [("C", False), ("#x", True)]),
        ("(#parenthese) ok", [("(", False), ("#parenthese)", True), (" ok", False)]),
        ("#emoji😀fin", [("#emoji😀fin", True)]),
        (
            "#équipe_rh #2026 #a_b",
            [("#équipe_rh", True), (" ", False), ("#2026", True), (" ", False), ("#a_b", True)],
        ),
        ("C# est", [("C# est", False)]),
        ("x #a\nb", [("x ", False), ("#a", True), ("\nb", False)]),
        ("a #b", [("a ", False), ("#b", True)]),
    ],
)
def test_a_hashtag_runs_from_its_sign_to_the_next_space(text, runs):
    assert hashtag_runs(text)[0] == runs


def test_a_text_written_inside_a_hashtag_continues_it_up_to_its_space():
    assert hashtag_runs("😀fin suite", opened=True) == ([("😀fin", True), (" suite", False)], False)


@pytest.mark.parametrize(
    ("text", "opened", "left_open"),
    [
        ("mot #tag", False, True),
        ("#tag fin", False, False),
        ("fin#", False, True),
        ("suite", True, True),
        ("suite fin", True, False),
        ("", True, True),
        ("", False, False),
    ],
)
def test_a_text_says_whether_it_ends_inside_a_hashtag(text, opened, left_open):
    assert hashtag_runs(text, opened)[1] is left_open


# --- What it reads as a hashtag keeps its letters ---


@pytest.mark.parametrize(
    ("markdown_text", "expected"),
    [
        ("**C#x**", f"{bold('C')}#x"),
        ("**#emoji😀fin**", "#emoji😀fin"),
        ("**#a_b-c**", "#a_b-c"),
        ("**(#parenthese) ici**", f"(#parenthese) {bold('ici')}"),
        ("**voir #gras ici**", f"{bold('voir')} #gras {bold('ici')}"),
    ],
)
def test_no_look_alike_inside_what_the_feed_reads_as_a_hashtag(markdown_text, expected):
    assert to_space(markdown_text, unicode_styling=True) == expected


def test_linkedins_reading_styles_what_it_does_not_read_as_a_hashtag():
    # the same documents, read as LinkedIn reads them: unchanged
    assert parse_markdown_to_post("**C#x**", unicode_styling=True) == bold("C#x")
    assert (
        parse_markdown_to_post("**#emoji😀fin**", unicode_styling=True) == f"#emoji😀{bold('fin')}"
    )


def test_a_lone_sign_is_no_hashtag_and_the_words_after_it_keep_their_style():
    assert to_space("**C# est**", unicode_styling=True) == f"{bold('C')}# {bold('est')}"


def test_a_struck_hashtag_takes_no_stroke():
    assert to_space("~~C#x~~", unicode_styling=True) == "C̶#x"


def test_a_hashtag_does_not_run_into_the_next_line():
    assert to_space("C#x\n**gras**", unicode_styling=True) == f"C#x\n{bold('gras')}"


def test_a_hashtag_does_not_run_into_the_next_paragraph():
    assert to_space("C#x\n\n**gras**", unicode_styling=True) == f"C#x\n\n{bold('gras')}"


def test_a_hashtag_does_not_run_into_the_next_item():
    assert to_space("- C#x\n- **deux**", unicode_styling=True) == f"• C#x\n• {bold('deux')}"


def test_without_look_alikes_the_text_is_the_same():
    source = "C#x, (#parenthese) et #emoji😀fin"
    assert to_space(source) == parse_markdown_to_post(source)


def test_typed_look_alikes_are_left_as_typed():
    # the author's own letters: another tag, as the feed will show
    assert to_space("#𝗴𝗿𝗮𝘀 ici") == "#𝗴𝗿𝗮𝘀 ici"


# --- Its fragments say they are a hashtag ---


def test_a_hashtag_after_a_letter_is_a_hashtag_fragment():
    (line,) = segments("C#x ici")
    assert line == [
        Segment("text", "C", 1),
        Segment("hashtag", "#x", 2),
        Segment("text", " ici", 4),
    ]


def test_what_follows_a_parsed_hashtag_up_to_the_space_is_part_of_it():
    (line,) = segments("#emoji😀fin suite")
    assert line == [
        Segment("hashtag", "#emoji", 6),
        Segment("hashtag", "😀fin", 5),
        Segment("text", " suite", 6),
    ]


def test_a_lone_sign_is_text():
    (line,) = segments("C# est")
    assert line == [Segment("text", "C# est", 6)]


# --- The count is what goes out ---


def test_the_count_and_the_text_agree(measured):
    for markdown_text in ["**C#x** et #emoji😀fin", "**(#parenthese) ici**", "~~a C#x b~~"]:
        text = to_space(markdown_text, unicode_styling=True)
        units = len(text.encode("utf-16-le")) // 2
        assert measured(markdown_text, unicode_styling=True, hashtags_end_at_space=True) == units, (
            markdown_text
        )


# --- A `#` written apart from the rest of its hashtag ---


def test_a_struck_sign_that_starts_a_hashtag_takes_no_stroke():
    render = render_post("~~C#~~.x", unicode_styling=True, hashtags_end_at_space=True)
    assert render.text == "C\u0336#.x"
    assert [(s.kind, s.display) for s in render.lines[0].segments] == [
        ("text", "C\u0336"),
        ("hashtag", "#"),
        ("hashtag", ".x"),
    ]


@pytest.mark.parametrize("markdown_text", ["C#**x**", "C#<b>x</b>"])
def test_a_sign_and_the_word_after_it_written_apart_are_one_hashtag(markdown_text):
    (line,) = segments(markdown_text, unicode_styling=True)
    assert [(s.kind, s.display) for s in line] == [
        ("text", "C"),
        ("hashtag", "#"),
        ("hashtag", "x"),
    ]


def test_a_sign_before_a_parsed_hashtag_starts_it():
    (line,) = segments("Merci C##tag")
    assert [(s.kind, s.display) for s in line] == [
        ("text", "Merci C"),
        ("hashtag", "#"),
        ("hashtag", "#tag"),
    ]


def test_a_sign_ending_the_post_stays_text():
    (line,) = segments("C#")
    assert [(s.kind, s.display) for s in line] == [("text", "C"), ("text", "#")]


def test_a_sign_ending_a_line_does_not_reach_the_next():
    first, second = segments("fin #\n#tag")
    assert [s.kind for s in first] == ["text", "text"]
    assert second == [Segment("hashtag", "#tag", 4)]


def test_a_parsed_hashtag_runs_on_into_a_styled_word():
    (line,) = segments("#x~~y~~", unicode_styling=True)
    assert [(s.kind, s.display) for s in line] == [("hashtag", "#x"), ("hashtag", "y")]


# --- The strike reads across the cut ---


def test_the_space_beside_an_emoji_ending_a_hashtag_is_not_struck():
    # as without the option: a stroke on that space runs into the picture
    expected = "a\u0336 \u0336#tag😀 b\u0336"
    assert to_space("~~a #tag😀 b~~", unicode_styling=True) == expected
    assert parse_markdown_to_post("~~a #tag😀 b~~", unicode_styling=True) == expected


# --- Every place a hashtag can stand ---


@pytest.mark.parametrize(
    ("markdown_text", "expected"),
    [
        ("C#x  \n**y**", f"C#x\n{bold('y')}"),
        ("| a C#x | **b** |\n|---|---|", f"a C#x — {bold('b')}"),
        ("> C#x\n> **y**", f"> C#x\n> {bold('y')}"),
        ("# C#x\n\n**y**", f"C#x\n\n{bold('y')}"),
        ("1. C#x\n2. **y**", f"1. C#x\n2. {bold('y')}"),
        ("- [ ] C#x\n- [ ] **y**", f"[ ] C#x\n[ ] {bold('y')}"),
        ("- a\n  - C#x\n  - **y**", f"• a\n  • C#x\n  • {bold('y')}"),
        # a code span takes its style too, up to the hashtag
        ("**`C#x` y**", f"{bold('C')}#x {bold('y')}"),
    ],
)
def test_a_hashtag_keeps_its_letters_wherever_it_stands(markdown_text, expected):
    assert to_space(markdown_text, unicode_styling=True) == expected


@pytest.mark.parametrize("space", ["\u00a0", "\u3000", "\u2028"])
def test_any_space_ends_a_hashtag(space):
    assert hashtag_runs(f"#a{space}b")[0] == [("#a", True), (f"{space}b", False)]


def test_a_zero_width_space_is_no_space():
    assert hashtag_runs("#a\u200bb")[0] == [("#a\u200bb", True)]


# --- A struck sign ---


def test_a_struck_lone_sign_takes_no_stroke():
    # struck, `#̶` would be read as a hashtag by such a feed
    render = render_post("~~C# est~~", unicode_styling=True, hashtags_end_at_space=True)
    assert render.text == "C̶# ̶e̶s̶t̶"
    assert {s.kind for line in render.lines for s in line.segments} == {"text"}


def test_a_sign_in_the_middle_of_struck_words_takes_no_stroke():
    assert to_space("~~a # b~~", unicode_styling=True) == "a̶ ̶# ̶b̶"


# --- Edges the rule decides ---


def test_the_words_after_an_address_ending_on_a_fragment_continue_it():
    # the feed reads `#x` in the address up to the next space
    render = render_post("[voir](https://e.fr/#x)suite", hashtags_end_at_space=True)
    assert [(s.kind, s.display) for s in render.lines[0].segments][-1] == ("hashtag", "suite")


def test_a_code_block_is_written_as_written():
    # its lines are not read for hashtags: a preview draws them as text
    (line,) = segments("    #include x")
    assert line == [Segment("text", "    #include x", 14)]
