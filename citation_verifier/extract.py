"""Find the quoted passages of a document and split stitched quotations."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import normalize

# Special characters are written by name, never pasted: a curly mark and a
# straight one are easy to confuse on screen.
_OPEN = "\N{LEFT DOUBLE QUOTATION MARK}"
_CLOSE = "\N{RIGHT DOUBLE QUOTATION MARK}"

# A straight pair or a curly pair on one line. Marks pair up in the order they
# appear, whatever lies between them; length is judged later. Pairing only the
# long stretches would let a short quoted term shift every pair after it.
# Curly marks have a direction, so a curly pair never holds another opening
# mark: one left open stays unpaired instead of swallowing the quotation that
# follows it.
_PAIR = re.compile(f'"([^"]*)"|{_OPEN}([^{_OPEN}{_CLOSE}]*){_CLOSE}')
_MARK = re.compile(f'["{_OPEN}{_CLOSE}]')

# Omission marks that join the fragments of a stitched quotation: three or more
# dots, written together or set apart by single spaces (". . ."), or the
# one-character ellipsis, bare or inside brackets. The spaces around a mark are
# left to normalization.
_DOTS = r"(?:\.(?:[ \N{NO-BREAK SPACE}]\.){2,}|\.{3,}|\N{HORIZONTAL ELLIPSIS})"
_OMISSION = re.compile(rf"\[\s*{_DOTS}\s*\]|\(\s*{_DOTS}\s*\)|{_DOTS}")
# How a stretch opens when it begins with an omission mark made of dots.
_OPENS_WITH_DOTS = re.compile(r"\.[ \N{NO-BREAK SPACE}]?\.")

# Words that whoever quotes adds in square brackets so that a passage reads on
# its own: "they [the drivers] would", "the [overtime] alert". A pair of
# brackets counts when it holds letters and no digit. Three other uses of
# brackets are left to the steps that read them: "[sic]", an omission mark, and
# one letter at the head of a word ("[T]he").
_ADDED = re.compile(
    r"\[(?!\s*sic\s*\])(?![^\W\d_]\][^\W\d_])(?=[^\[\]\n\d]*?[^\W\d_])([^\[\]\n\d]*)\]",
    re.IGNORECASE,
)

_CLOSING = ",;:.!?)]}"
_OPENING = "([{"

UNPAIRED_MARK = "unpaired quotation mark"
BETWEEN_QUOTATIONS = "text between two quotations"


@dataclass(frozen=True)
class Quote:
    """A stretch of text between quotation marks, or the trace of marks that did not pair.

    ``artifact`` is empty for a stretch that reads as a quotation. Otherwise it
    says why the stretch is set aside instead of being judged.
    """

    line: int
    text: str
    artifact: str = ""


def extract_quotes(document: str) -> list[Quote]:
    """Return every quoted stretch of ``document``, line by line."""
    quotes: list[Quote] = []
    for number, line in enumerate(document.split("\n"), start=1):
        cursor = 0
        stray = None
        for match in _PAIR.finditer(line):
            stray = stray or _MARK.search(line, cursor, match.start())
            cursor = match.end()
            inner = match.group(1) if match.group(1) is not None else match.group(2)
            if inner.strip():
                reason = BETWEEN_QUOTATIONS if _reads_like_a_gap(inner) else ""
                quotes.append(Quote(number, inner.strip(), reason))
        stray = stray or _MARK.search(line, cursor)
        if stray:
            # A mark with no partner: whatever it was meant to open or close
            # was not checked, and the report has to say so.
            quotes.append(Quote(number, line[stray.start():].strip(), UNPAIRED_MARK))
    return quotes


def _reads_like_a_gap(inner: str) -> bool:
    """True when the text between two marks reads like what separates two quotations.

    Such text starts where a quotation has just closed (a space or closing
    punctuation) and ends where the next one is about to open (a space or an
    opening bracket). Both ends must agree before a pair is set aside, because
    setting aside a real quotation is worse than judging a gap.
    """
    first, last = inner[0], inner[-1]
    after_a_close = first.isspace() or (first in _CLOSING and not _OPENS_WITH_DOTS.match(inner))
    before_an_open = last.isspace() or last in _OPENING
    return after_a_close and before_an_open


def split_fragments(text: str, min_length: int) -> list[str]:
    """Split a quotation at its omission marks.

    Returns the normalized fragments in the order quoted, or nothing when none
    of them has ``min_length`` characters: such a quotation is too short to
    judge. Once one fragment is long enough, every fragment is returned, the
    short ones too. A short string on its own may be a term or a label; a short
    piece of a quotation is part of what the quotation claims.
    """
    fragments = [normalize(part) for part in _OMISSION.split(text)]
    fragments = [fragment for fragment in fragments if fragment]
    if any(len(fragment) >= min_length for fragment in fragments):
        return fragments
    return []


def split_added_words(text: str) -> tuple[str, list[str]]:
    """Take the words added in square brackets out of a quotation.

    Returns the quotation without them and what each pair of brackets held,
    as it was written. The list is empty when the quotation has no such
    brackets.
    """
    added = [" ".join(match.group(1).split()) for match in _ADDED.finditer(text)]
    return _ADDED.sub(" ", text), added
