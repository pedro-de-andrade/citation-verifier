"""Normalization applied to both sides of every comparison.

A quotation is checked by searching for it in the source, so every difference
that a faithful quotation may have from its source without changing a word has
to be removed first, from the quotation and from the source alike. Each step
below exists for one such difference.

When the tool raises a false alarm, the fix belongs here, unless the difference
comes from the way one side is read: the tags of an HTML source (``sources``),
the omission marks of a quotation (``extract``), the words it adds in square
brackets (``verify``). The minimum passage length is never lowered to make an
alarm go away.

Special characters are written by name in this file, never pasted: several of
them are invisible or look like an ordinary hyphen or comma.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from itertools import accumulate

_MINUS_SIGN = "\N{MINUS SIGN}"

# The hyphens that can sit inside a word. After decomposition the non-breaking
# hyphen is already a plain HYPHEN, so these two cover all of them.
_HYPHENS = "-\N{HYPHEN}"

# "(sic)" and "[sic]" are written by whoever quotes; the source never has them.
_SIC = re.compile(r"[(\[]\s*sic\s*[)\]]", re.IGNORECASE)

# Markdown emphasis and code marks. Asterisks and backticks always go. A run of
# underscores goes only at a word boundary ("_emphasis_"), so an identifier such
# as "due_date" keeps its underscore: the rule Markdown itself follows.
_MARKUP = re.compile(r"[*`]+|(?<!\w)_+(?!_)|(?<!_)_+(?!\w)")

# A Markdown link, "[text](address)", is read as its text: the reader of the
# page never sees the address. An image, "![text](address)", is read the same
# way. What stands in the round brackets has to look like an address: no space
# in it, and a slash, a dot, a hash sign or a colon somewhere. A title in double
# quotes may follow it. "clause 4[b](ii)" and "handlers[event](payload)" are
# not links, and keep every character.
_LINK = re.compile(
    r"!?\[([^\[\]\n]*)\]"
    r"\((?=[^()\s]*[/.#:])(?:[^()\s]|\([^()\s]*\))*(?:[ \t]+\"[^\"\n]*\")?\)"
)

# A Markdown footnote mark, "[^1]" or "[^label]", points to a note and is not a
# word of the sentence it stands in. The same mark followed by a colon opens the
# note; the text of the note stays, since it is text of the source.
_FOOTNOTE_MARK = re.compile(r"\[\^[^\]\s]+\]:?")

# Markdown strikethrough, "~~text~~", marks words that were taken out of the
# source. They are no longer what it says, so they go together with the marks.
# As in Markdown, the opening mark has a character right after it, the closing
# mark has one right before it, and both stand on one line.
_STRUCK = re.compile(r"~~(?=\S)(?:(?!~~)[^\n])*(?<=\S)~~")

# One letter in square brackets at the head of a word, "[T]he": whoever quotes
# changed its case to fit the sentence. The word is the same, so the brackets
# go and the letter joins the rest of it.
_LETTER_IN_BRACKETS = re.compile(r"\[([^\W\d_])\](?=[^\W\d_])")

# Trademark signs are set next to a name by the publisher and dropped by whoever
# quotes it. Decomposed, the first two would become the letters "TM" and "SM".
_TRADEMARKS = str.maketrans(
    dict.fromkeys("\N{TRADE MARK SIGN}\N{SERVICE MARK}\N{REGISTERED SIGN}", " ")
)

# A mark written with nothing around it but the two halves of one number or one
# word: "2,000", "3.5", "10:30", "10/12/2026", "10-20", "non-refundable",
# "twenty-one". The text compared is the same with or without it; what changes
# is that a quotation may not begin or end at such a mark (see ``Source.find``).
# While the other steps run, a private-use character holds the place of each one.
# A hyphen between a digit and a letter is left out: "Step 2-Submit the claim"
# is a label followed by a sentence more often than it is one word.
_NUMBER_MARK = re.compile(r"(?<=\d)[.,:](?=\d)")
# A range of numbers is also written with an en dash or a figure dash. Directly
# between two digits such a dash is read as the hyphen it is compared as, so
# both spellings of "10-20" are one piece. Anywhere else a dash separates.
_RANGE_DASHES = "\N{FIGURE DASH}\N{EN DASH}"
_RANGE_DASH = re.compile(rf"(?<=\d)[{_RANGE_DASHES}](?=\d)")
# A number written with no mark between its thousands, "10000", is compared in
# groups of three digits counted from the right: the form that "10,000",
# "10.000" and "10 000" already take. A run of up to three digits has nothing
# to group.
_UNGROUPED_DIGITS = re.compile(r"\d{4,}")
_NUMBER_SLASH = re.compile(r"(?<=\d)/(?=\d)")
_WORD_HYPHEN = re.compile(r"(?<=\d)-(?=\d)|(?<=[^\W\d_])-(?=[^\W\d_])")
_HELD_SPACE, _HELD_SLASH, _HELD_HYPHEN = chr(0xE000), chr(0xE001), chr(0xE002)
_HELD = re.compile(f"[{_HELD_SPACE}{_HELD_SLASH}{_HELD_HYPHEN}]")
_RELEASE = str.maketrans({_HELD_SPACE: " ", _HELD_SLASH: "/", _HELD_HYPHEN: "-"})

# A hyphen that ends a line, with letters right before it and the rest of the
# word on the next line: "fork-" and "lift", but also "high-" and "visibility".
# Text converted from a PDF divides words this way, and nothing in it says
# whether the hyphen belongs to the word. It is left out of the text, and its
# place is remembered so that a quotation may write it or not (see
# ``Source.find_span``). One more private-use character holds the place.
_LINE_HYPHEN = re.compile(r"(?<=[^\W\d_])-[ \t]*\r?\n[ \t]*(?=[^\W\d_])")
_HELD_LINE_HYPHEN = chr(0xE003)

# Sentence punctuation, brackets, straight and low quotation marks and table
# bars separate words without being words. Symbols that carry meaning inside a
# sentence (% / & + = # @ $) are deliberately absent from this list.
_SEPARATORS = str.maketrans(
    dict.fromkeys(
        ".,;:!?()[]{}\"'|"
        "\N{INVERTED EXCLAMATION MARK}\N{INVERTED QUESTION MARK}"
        "\N{DOUBLE LOW-9 QUOTATION MARK}\N{SINGLE LOW-9 QUOTATION MARK}",
        " ",
    )
)

_WHITESPACE = re.compile(r"\s+")
_AROUND_HYPHEN = re.compile(r" ?- ?")

# What a minus sign at the start of a passage stands before: a number, or an
# amount with its currency sign ("$5", "R$ 50", "US$250"). The sign itself is
# checked by its Unicode category, which a pattern cannot name.
_NUMBER_AHEAD = re.compile(r"(?:[^\W\d_]{0,3}([^\w\s]) ?)?\d")


def _fold(char: str) -> str:
    """Return what one decomposed character becomes: itself, a stand-in, or nothing."""
    if unicodedata.combining(char):
        return ""  # accents and other combining marks
    category = unicodedata.category(char)
    if category == "Cf":
        return ""  # invisible format characters: zero-width space, soft hyphen, byte-order mark
    if char in _HYPHENS:
        return "-"
    if category == "Pd" or char == _MINUS_SIGN:
        return " - "  # a dash of any width separates; the spaces are tightened at the end
    if category in ("Pi", "Pf"):
        return " "  # typographic quotation marks and apostrophes
    if category == "Co":
        return " "  # private use: no agreed meaning, and the place holders stay ours
    return char


@lru_cache(maxsize=None)
def _space_after(signs: str) -> re.Pattern[str]:
    """Return the pattern for the space between one of ``signs`` and the digits after it.

    An amount is written "R$ 50" or "R$50" by different hands. The pattern is
    made for the currency signs a text holds, since a pattern cannot ask for a
    Unicode category.
    """
    return re.compile(rf"(?<=[{re.escape(signs)}])[ \t]+(?=\d)")


def _in_threes(match: re.Match[str]) -> str:
    """Return a run of digits in groups of three from the right, held together as one number."""
    digits = match.group()
    head = len(digits) % 3 or 3
    groups = [digits[:head], *(digits[start:start + 3] for start in range(head, len(digits), 3))]
    return _HELD_SPACE.join(groups)


def _without_edge_dashes(text: str) -> str:
    """Drop the dashes left at the two ends of a passage, unless one may be a minus sign.

    A list marker or a dash copied along with a quotation says nothing. Next to
    a number the dash stays: "-5" is not "5", and "1,200.00-", the way ledgers
    print a negative amount, is not "1,200.00".
    """
    bare = text.rstrip("-")
    if not bare or not bare[-1].isdigit():
        text = bare
    bare = text.lstrip("-")
    ahead = _NUMBER_AHEAD.match(bare)
    if ahead is None or (ahead.group(1) and unicodedata.category(ahead.group(1)) != "Sc"):
        text = bare
    return text


def normalize(text: str) -> str:
    """Return ``text`` in the form in which passages are compared."""
    return _normalize(text)[0]


def normalize_with_joins(text: str) -> tuple[str, frozenset[int]]:
    """Return the normalized text and where it joins one number or one word.

    The second value holds the positions, in the returned text, of the marks
    that stood between two digits or inside a hyphenated word.
    """
    return _normalize(text)[:2]


def normalize_source(text: str) -> tuple[str, frozenset[int], frozenset[int]]:
    """Return the normalized text, its joins, and where a line ended in a hyphen.

    The third value holds the positions, in the returned text, where a word
    was divided by a hyphen at the end of a line. The text itself holds the
    word in one piece, without that hyphen.
    """
    return _normalize(text)


def _normalize(text: str) -> tuple[str, frozenset[int], frozenset[int]]:
    """Return the compared form of ``text``, its joins and its line-end hyphens."""
    # What Markdown adds around the words goes first, while its brackets are
    # still brackets. A note mark before a link, so it is never taken for the
    # text of one.
    text = _FOOTNOTE_MARK.sub(" ", text)
    text = _LINK.sub(r"\1", text)
    text = _STRUCK.sub("", text)
    text = _LETTER_IN_BRACKETS.sub(r"\1", text)
    # Compatibility decomposition splits accented letters into letter + mark and
    # unfolds ligatures, non-breaking spaces and the one-character ellipsis.
    text = unicodedata.normalize("NFKD", text.translate(_TRADEMARKS))
    text = _RANGE_DASH.sub("-", text)
    # One table for the distinct characters of this text. The result does not
    # depend on the order in which the set is visited.
    distinct = set(text)
    text = text.translate({ord(char): _fold(char) for char in distinct})
    # Emphasis goes first: "sic" is often set in italics inside its brackets.
    text = _MARKUP.sub("", text)
    text = _SIC.sub(" ", text)
    # Sorted, so the same signs always make the same pattern.
    currency_signs = "".join(sorted(char for char in distinct if unicodedata.category(char) == "Sc"))
    if currency_signs:
        text = _space_after(currency_signs).sub("", text)
    # From here on a private-use character holds the place of every mark that
    # must survive the steps below: they are counted and released at the end.
    text = _LINE_HYPHEN.sub(_HELD_LINE_HYPHEN, text)
    text = _NUMBER_MARK.sub(_HELD_SPACE, text)
    text = _UNGROUPED_DIGITS.sub(_in_threes, text)
    text = _NUMBER_SLASH.sub(_HELD_SLASH, text)
    text = _WORD_HYPHEN.sub(_HELD_HYPHEN, text)
    text = text.translate(_SEPARATORS)
    # Whitespace is collapsed before hyphens are tightened, so each pattern reads
    # the text once, however long a run of blank lines is.
    text = _WHITESPACE.sub(" ", text).strip()
    # "a - b" and "a-b" are the same text set by different hands.
    text = _without_edge_dashes(_AROUND_HYPHEN.sub("-", text).casefold())
    # The hyphens that ended a line leave the text here, once nothing else
    # changes its length: each one is remembered by where the text closes up.
    pieces = text.split(_HELD_LINE_HYPHEN)
    line_hyphens = frozenset(accumulate(len(piece) for piece in pieces[:-1]))
    text = "".join(pieces)
    joins = frozenset(match.start() for match in _HELD.finditer(text))
    return text.translate(_RELEASE), joins, line_hyphens
