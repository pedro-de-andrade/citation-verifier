"""Judge every quoted passage of a document against the declared sources."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .closest import Closest, closest_passage
from .extract import Quote, extract_quotes, split_fragments
from .sources import Source

# Below this many characters a quoted string is a term or a label, not a
# citation. False alarms are fixed in normalization, never by lowering this.
DEFAULT_MIN_LENGTH = 30

OK = "ok"  # every fragment found in one source, in the order quoted
STITCHED = "stitched"  # every fragment found, but scattered: other sources or another order
FAIL = "fail"  # at least one fragment found nowhere, or only by cutting a word or a number
SHORT = "short"  # nothing long enough to check; counted, not judged
ARTIFACT = "artifact"  # quotation marks that did not pair; counted, not judged
STATUSES = (OK, STITCHED, FAIL, SHORT, ARTIFACT)


@dataclass(frozen=True)
class Result:
    """What the check concluded about one quoted stretch of the document."""

    line: int
    text: str
    status: str
    found_in: tuple[str, ...] = ()
    fragments_checked: int = 0
    fragments_skipped: int = 0
    fragments_missing: int = 0
    not_found: str = ""
    closest: Closest | None = None
    reason: str = ""

    def to_dict(self) -> dict:
        """Return the fields that mean something for this status."""
        data: dict = {"line": self.line, "text": self.text, "status": self.status}
        if self.status in (OK, STITCHED, FAIL):
            data["fragments_checked"] = self.fragments_checked
            data["fragments_skipped"] = self.fragments_skipped
        if self.status in (OK, STITCHED):
            data["found_in"] = list(self.found_in)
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
    fragments, skipped = split_fragments(quote.text, min_length)
    if not fragments:
        return Result(quote.line, quote.text, SHORT)
    counted = {"fragments_checked": len(fragments), "fragments_skipped": skipped}

    for source in sources:
        if _holds_in_order(source, fragments):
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


def _holds_in_order(source: Source, fragments: Sequence[str]) -> bool:
    """True when ``source`` contains every fragment, each one after the previous."""
    position = 0
    for fragment in fragments:
        found = source.find(fragment, position)
        if found < 0:
            return False
        position = found + len(fragment)
    return True


def _first_source_with(fragment: str, sources: Sequence[Source]) -> str | None:
    for source in sources:
        if source.find(fragment) >= 0:
            return source.name
    return None
