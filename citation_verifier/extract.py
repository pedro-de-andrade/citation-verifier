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
_STRAIGHT = re.compile('"')
_CURLY = re.compile(f"[{_OPEN}{_CLOSE}]")

# A quotation left open at the end of a line goes on in the next lines of its
# paragraph. This is where a paragraph ends: a heading, an item of a list, a
# row of a table, a code fence, a rule. An empty line ends one too.
_NEW_BLOCK = re.compile(r"\s*(?:#{1,6}(?:\s|$)|[-*+]\s|\d{1,9}[.)]\s|\||`{3}|~{3}|(?:[-*_=]\s*){3,}$)")
# What the next line brings before its text: indentation, block-quote marks.
_LEAD = re.compile(r"[ \t]*(?:>[ \t]?)*")
# How many lines a quotation may run over. A mark that never closes must not
# take the rest of a long paragraph with it.
MAX_LINES = 15

# Emphasis marks around a quotation are not text: *"..."* opens like "...".
_EMPHASIS = "*_"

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


@dataclass
class _Opened:
    """A quotation whose opening mark is the last mark of its line."""

    line: int
    closing: str  # the mark that closes it
    text: str  # what it holds so far
    shown: str  # the mark and the rest of its line: what the report shows if it never closes
    lines: int = 1  # how many lines it has run over

    def left_open(self) -> Quote:
        # A mark with no partner: whatever it was meant to open was not
        # checked, and the report has to say so.
        return Quote(self.line, self.shown, UNPAIRED_MARK)


def extract_quotes(document: str) -> list[Quote]:
    """Return every quoted stretch of ``document``.

    Marks pair up in the order they appear on a line. A quotation whose
    opening mark is the last mark of its line goes on in the next lines of the
    same paragraph, over ``MAX_LINES`` lines at most. It is reported at the
    line where it opens.
    """
    quotes: list[Quote] = []
    opened: _Opened | None = None
    for number, line in enumerate(document.split("\n"), start=1):
        rest = line
        if opened is not None:
            body = line[_LEAD.match(line).end():]
            mark = (_STRAIGHT if opened.closing == '"' else _CURLY).search(body)
            if _ends_a_paragraph(line) or opened.lines == MAX_LINES:
                closes = False
            elif mark is None:
                opened.text += " " + body.strip()
                opened.lines += 1
                continue
            else:
                # The next mark closes the quotation unless it opens another one.
                closes = mark.group() == opened.closing and not _opens_a_quotation(body, mark)
            if closes:
                inner = f"{opened.text} {body[:mark.start()]}"
                if inner.strip():
                    quotes.append(Quote(opened.line, " ".join(inner.split())))
                rest = body[mark.end():]
            else:
                quotes.append(opened.left_open())
        opened = _read_line(number, rest, quotes)
    if opened is not None:
        quotes.append(opened.left_open())
    return quotes


def _read_line(number: int, line: str, quotes: list[Quote]) -> _Opened | None:
    """Add the quotations of one line to ``quotes``. Return the one it leaves open, if any."""
    cursor = 0
    strays: list[re.Match[str]] = []
    for match in _PAIR.finditer(line):
        strays += _MARK.finditer(line, cursor, match.start())
        cursor = match.end()
        inner = match.group(1) if match.group(1) is not None else match.group(2)
        if inner.strip():
            reason = BETWEEN_QUOTATIONS if _reads_like_a_gap(inner) else ""
            quotes.append(Quote(number, inner.strip(), reason))
    strays += _MARK.finditer(line, cursor)
    if not strays:
        return None
    last = strays[-1]
    if len(strays) == 1 and last.start() >= cursor and _opens_a_quotation(line, last):
        closing = '"' if last.group() == '"' else _CLOSE
        return _Opened(number, closing, line[last.end():].rstrip(), line[last.start():].strip())
    # A mark with no partner: whatever it was meant to open or close was not
    # checked, and the report has to say so.
    quotes.append(Quote(number, line[strays[0].start():].strip(), UNPAIRED_MARK))
    return None


def _ends_a_paragraph(line: str) -> bool:
    return not line.strip() or _NEW_BLOCK.match(line) is not None


def _opens_a_quotation(line: str, mark: re.Match[str]) -> bool:
    """True when a mark stands where a quotation begins.

    A curly mark says so itself. A straight one is read by what comes before
    it: the head of the line, a space or an opening bracket. A mark glued to a
    word or to a number does not open a quotation: it closes one, or it is an
    inch sign.
    """
    if mark.group() != '"':
        return mark.group() == _OPEN
    before = line[:mark.start()].rstrip(_EMPHASIS)
    return not before or before[-1].isspace() or before[-1] in _OPENING


def _reads_like_a_gap(inner: str) -> bool:
    """True when the text between two marks reads like what separates two quotations.

    Such text starts where a quotation has just closed (a space or closing
    punctuation) and ends where the next one is about to open (a space or an
    opening bracket). Both ends must agree before a pair is set aside, because
    setting aside a real quotation is worse than judging a gap. Emphasis marks
    at the two ends are set aside first: between *"..."* and *"..."* they
    belong to the quotations, not to the text.
    """
    bare = inner.strip(_EMPHASIS)
    if not bare.strip():
        bare = inner  # nothing but emphasis marks: read as it is
    first, last = bare[0], bare[-1]
    after_a_close = first.isspace() or (first in _CLOSING and not _OPENS_WITH_DOTS.match(bare))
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
