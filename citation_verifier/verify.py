"""Judge every quoted passage of a document against the declared sources."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

from .closest import Closest, closest_passage
from .extract import Quote, extract_quotes, split_added_words, split_fragments
from .normalize import normalize
from .sources import Source

# Below this many characters a quoted string is a term or a label, not a
# citation. False alarms are fixed in normalization, never by lowering this.
DEFAULT_MIN_LENGTH = 30

# Words added in square brackets are set aside only when the source uses them
# within this many characters of the passage: about a paragraph on each side.
NEARBY = 300
# The brackets must hold one word of at least this many letters. "[not]" and
# "[no]" turn a sentence around and are never set aside.
MIN_ADDED_WORD = 4

_WORD = re.compile(r"[^\W\d_]+")

OK = "ok"
BRACKETED = "bracketed"
STITCHED = "stitched"
FAIL = "fail"
SHORT = "short"
ARTIFACT = "artifact"
STATUSES = (OK, BRACKETED, STITCHED, FAIL, SHORT, ARTIFACT)

# What each status means, in the words shown to whoever uses the tool. The help
# text prints them, and the README files repeat them: a test compares the three.
# A fragment is a quotation, or each part of one that is split at omission marks.
MEANINGS = {
    OK: "every fragment is in one source, in the order quoted",
    BRACKETED: (
        "ok only without the words it adds in square brackets, which the source uses "
        "near the passage; listed for a reviewer"
    ),
    STITCHED: (
        "every fragment is in the sources, but in different sources or in another "
        "order; listed for a reviewer"
    ),
    FAIL: (
        "a fragment is in no source, or only by cutting a word or a number; listed "
        "with the closest passage"
    ),
    SHORT: "none of its fragments reaches the minimum length; counted, not judged",
    ARTIFACT: "quotation marks that did not pair; listed, not judged",
}


@dataclass(frozen=True)
class Result:
    """What the check concluded about one quoted stretch of the document."""

    line: int
    text: str
    status: str
    found_in: tuple[str, ...] = ()
    # What each pair of square brackets held, when the quotation was judged without them.
    set_aside: tuple[str, ...] = ()
    fragments_checked: int = 0
    fragments_missing: int = 0
    not_found: str = ""
    closest: Closest | None = None
    reason: str = ""

    def to_dict(self) -> dict:
        """Return the fields that mean something for this status."""
        data: dict = {"line": self.line, "text": self.text, "status": self.status}
        if self.status in (OK, BRACKETED, STITCHED, FAIL):
            data["fragments_checked"] = self.fragments_checked
        if self.status in (OK, BRACKETED, STITCHED):
            data["found_in"] = list(self.found_in)
        if self.status == BRACKETED:
            data["set_aside"] = list(self.set_aside)
        if self.status == FAIL:
            data["fragments_missing"] = self.fragments_missing
            data["not_found"] = self.not_found
            data["closest"] = None if self.closest is None else {
                "source": self.closest.source,
                "text": self.closest.text,
                "score": self.closest.score,
                "inside_word": self.closest.inside_word,
            }
        if self.status == ARTIFACT:
            data["reason"] = self.reason
        return data


def check_document(
    document: str, sources: Sequence[Source], min_length: int = DEFAULT_MIN_LENGTH
) -> list[Result]:
    """Check every quoted stretch of ``document`` against ``sources``."""
    return [_check(quote, sources, min_length) for quote in extract_quotes(document)]


def count_statuses(results: Iterable[Result]) -> dict[str, int]:
    """Return how many results fell into each status, in a fixed order."""
    counts = dict.fromkeys(STATUSES, 0)
    for result in results:
        counts[result.status] += 1
    return counts


def _check(quote: Quote, sources: Sequence[Source], min_length: int) -> Result:
    if quote.artifact:
        return Result(quote.line, quote.text, ARTIFACT, reason=quote.artifact)
    result = _judge(quote, sources, min_length)
    if result.status in (FAIL, STITCHED):
        # Read as text, a word added in brackets is missing from the source or
        # stands somewhere else in it. Either way the quotation is read again.
        return _judge_without_added_words(quote, sources, min_length) or result
    return result


def _judge(quote: Quote, sources: Sequence[Source], min_length: int) -> Result:
    """Judge a quotation by the words between its marks, all of them."""
    fragments = split_fragments(quote.text, min_length)
    if not fragments:
        return Result(quote.line, quote.text, SHORT)
    counted = {"fragments_checked": len(fragments)}

    for source in sources:
        if _spans_in_order(source, fragments) is not None:
            return Result(quote.line, quote.text, OK, found_in=(source.name,), **counted)

    homes = [_first_source_with(fragment, sources) for fragment in fragments]
    missing = [fragment for fragment, home in zip(fragments, homes) if home is None]
    if not missing:
        scattered = tuple(dict.fromkeys(home for home in homes if home))
        return Result(quote.line, quote.text, STITCHED, found_in=scattered, **counted)

    # Report the first fragment that is actually missing, not the first one quoted.
    return Result(
        quote.line,
        quote.text,
        FAIL,
        fragments_missing=len(missing),
        not_found=missing[0],
        closest=closest_passage(missing[0], sources),
        **counted,
    )


def _judge_without_added_words(
    quote: Quote, sources: Sequence[Source], min_length: int
) -> Result | None:
    """Judge a quotation again with the words in square brackets set aside.

    For a quotation that came out ``fail`` or ``stitched``. Whoever quotes may
    add words in square brackets so that a passage reads on its own: "they
    [the drivers] would". The source does not have them in that place, so the
    quotation is read without them. It passes only when the rest is in one
    source, in the order quoted, and that source uses every added word close
    to the passage: a clarification names something the source is talking
    about there. None when the quotation has no such brackets, or does not
    pass this way.

    A quotation that passes this way is ``bracketed``, not ``ok``: the added
    words were never compared, and only a reader can say what they do to the
    sentence. The result carries them so that the report can show them.
    """
    bare, added = split_added_words(quote.text)
    words = [_WORD.findall(normalize(inside)) for inside in added]
    if not words or not all(_may_be_set_aside(inside) for inside in words):
        return None
    fragments = split_fragments(bare, min_length)
    if not fragments:
        return None
    for source in sources:
        spans = _spans_in_order(source, fragments)
        if spans is not None and _uses_nearby(source, spans, words):
            return Result(
                quote.line,
                quote.text,
                BRACKETED,
                found_in=(source.name,),
                set_aside=tuple(added),
                fragments_checked=len(fragments),
            )
    return None


def _may_be_set_aside(words: Sequence[str]) -> bool:
    return any(len(word) >= MIN_ADDED_WORD for word in words)


def _uses_nearby(
    source: Source, spans: Sequence[tuple[int, int]], added: Sequence[Sequence[str]]
) -> bool:
    """True when ``source`` uses every added word within ``NEARBY`` of the passage."""
    text = source.text
    # Widened to whole words, so a word cut by the edge never passes for another.
    begin = text.rfind(" ", 0, max(0, spans[0][0] - NEARBY)) + 1
    end = text.find(" ", spans[-1][1] + NEARBY)
    nearby = set(_WORD.findall(text[begin:] if end < 0 else text[begin:end]))
    return all(word in nearby for words in added for word in words)


def _spans_in_order(source: Source, fragments: Sequence[str]) -> list[tuple[int, int]] | None:
    """Return where ``source`` holds each fragment, each one after the previous, or None."""
    spans: list[tuple[int, int]] = []
    position = 0
    for fragment in fragments:
        span = source.find_span(fragment, position)
        if span is None:
            return None
        spans.append(span)
        position = span[1]
    return spans


def _first_source_with(fragment: str, sources: Sequence[Source]) -> str | None:
    for source in sources:
        if source.find(fragment) >= 0:
            return source.name
    return None
