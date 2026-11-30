"""`#tag`, read as a hashtag before any mark inside it."""

import re

# A hashtag as LinkedIn reads one — measured in its own composer: `#`, then
# letters, digits or underscores, read before the marks inside it, so that
# `#équipe_rh` is one tag where the emphasis rule would have seen an `_` to
# open an italic. Not a heading: a heading is a block, decided line by line
# before any inline rule runs, and it needs a space after its `#`.
#
# | Before the `#`                              | A tag?                    |
# |---------------------------------------------|---------------------------|
# | a space, the start, `(`, `-`, `.`, `@`      | yes                       |
# | another `#` (`##tag`), an accented letter   | yes                       |
# | an ASCII letter or digit, `_`, `&`, `/`     | no: `C#`, `2#a`, `&#35;`  |
#
# A number is a tag (`#2026`), as on the feed.
HASHTAG = re.compile(r"(?<![A-Za-z0-9_&/])#\w+")

# A hashtag read up to the next space — the other reading a feed may have,
# TikTok's for one: from its `#` to the next space, whatever stands in
# between, and wherever the `#` stands. A post written for such a feed asks
# for it (`hashtags_end_at_space`): nothing in such a run takes a look-alike.
#
# | Written                         | The hashtag read                  |
# |---------------------------------|-----------------------------------|
# | `#parenthese)`, `#emoji😀fin`   | the whole run, sign and emoji too |
# | `C#x`                           | `#x`: after a letter as well      |
# | `#équipe_rh`, `#2026`, `#a_b`   | as written                        |
# | `#` followed by a space         | none                              |
#
# Measured on letters, punctuation and emoji after the `#`; a `#` followed by
# punctuation alone (`C#,`, `(#)`) or by another `#` is read as one too, as
# the rule says, unmeasured.
HASHTAG_TO_SPACE = re.compile(r"#\S+")
UP_TO_SPACE = re.compile(r"\S+")


def hashtag_runs(text: str, opened: bool = False) -> tuple[list[tuple[str, bool]], bool]:
    """`text` cut as a feed reading a hashtag up to the next space cuts
    it: `(run, is_hashtag)` pairs in their order, and whether the text ends
    inside a hashtag. `opened` says whether it begins inside one — the text
    written before it on the line left a `#` with no space after it.

    A text ending on its `#` leaves it open, the `#` itself plain: whether
    a word follows is the next text's to say."""
    runs: list[tuple[str, bool]] = []
    at = 0
    if opened:
        head = UP_TO_SPACE.match(text)
        if head:
            runs.append((head.group(0), True))
            at = head.end()
    for match in HASHTAG_TO_SPACE.finditer(text, at):
        if match.start() > at:
            runs.append((text[at : match.start()], False))
        runs.append((match.group(0), True))
        at = match.end()
    if at < len(text):
        runs.append((text[at:], False))
    # the word the text ends on, after its last space
    start = len(text)
    while start and not text[start - 1].isspace():
        start -= 1
    return runs, "#" in text[start:] or (opened and start == 0)


def hashtag(state, silent):
    if state.src[state.pos] != "#":
        return False
    match = HASHTAG.match(state.src, state.pos)
    if match is None:
        return False
    if not silent:
        token = state.push("hashtag", "", 0)
        token.meta = {"name": match.group(0)[1:]}
    state.pos = match.end()
    return True


def hashtag_plugin(md):
    md.inline.ruler.before("emphasis", "hashtag", hashtag)
