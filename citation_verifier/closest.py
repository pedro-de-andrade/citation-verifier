"""Find the passage of the sources closest to a fragment that was not found.

The answer has to be the same on every run, so nothing here depends on the
iteration order of a set: runs of words are kept in the order of the text and
every tie is broken explicitly.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from typing import Sequence

from .sources import GRAM_SIZE, Source

# Extra source words taken on each side of the expected position, so that a
# quotation that dropped or added a few words still lines up.
_MIN_PADDING = 4

# Candidate positions per source that are compared by actual similarity.
_SHORTLIST = 5


@dataclass(frozen=True)
class Closest:
    """The stretch of a source most similar to a fragment, and how similar it is."""

    source: str
    text: str
    score: float
    # True when the fragment is in the source letter for letter, but only as
    # part of longer words or numbers; ``text`` then shows them in full.
    inside_word: bool = False


def closest_passage(fragment: str, sources: Sequence[Source]) -> Closest | None:
    """Return the closest passage to ``fragment``, or None when nothing comes near.

    "Near" means sharing at least one run of ``GRAM_SIZE`` words. A fragment
    that shares none with any source has no candidate, which is the usual
    signature of an invented quotation.

    One case is answered before any of that: a fragment whose letters are in a
    source, but only by cutting a word or a number. The closest passage is then
    that very place, with the words it cut shown in full.
    """
    for source in sources:
        whole = source.whole_words_around(fragment)
        if whole is not None:
            return Closest(source.name, whole, _similarity(fragment, whole), inside_word=True)

    words = fragment.split(" ")
    # Distinct runs of the fragment, in the order of the text, each with the
    # position of its first occurrence.
    runs: dict[tuple[str, ...], int] = {}
    for position in range(len(words) - GRAM_SIZE + 1):
        runs.setdefault(tuple(words[position:position + GRAM_SIZE]), position)

    best_ratio, best_source, best_text = 0.0, "", ""
    for source in sources:
        for start in _likely_starts(runs, source):
            ratio, text = _aligned_stretch(words, source.words, start)
            if ratio > best_ratio:  # strict: on a tie, the earlier candidate stays
                best_ratio, best_source, best_text = ratio, source.name, text
    if not best_text:
        return None
    return Closest(best_source, best_text, _similarity(fragment, best_text))


def _similarity(fragment: str, text: str) -> float:
    """Return how alike two texts are, character by character, from 0 to 1.

    Computed once, for the candidate already chosen by its words: comparing
    characters is the expensive step. The result is in hundredths and rounded
    down with whole numbers, so a passage that is not identical never shows as
    1.00 and no value loses a hundredth to floating point.
    """
    matcher = difflib.SequenceMatcher(None, fragment, text, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return (200 * matched // (len(fragment) + len(text))) / 100


def _likely_starts(runs: dict[tuple[str, ...], int], source: Source) -> list[int]:
    """Return the word positions where the fragment most likely begins in ``source``.

    Each run found in the source votes for the start position it implies. Runs
    from one passage agree with each other; runs matched by chance do not. The
    vote only shortlists: the candidates are then compared by actual similarity,
    because in repetitive text a chance match can collect as many votes as the
    passage the quotation was taken from.
    """
    votes: dict[int, int] = {}
    for run, offset in runs.items():
        for position in source.gram_positions.get(run, ()):
            start = position - offset
            votes[start] = votes.get(start, 0) + 1
    # Most votes first; among equals, the earliest position.
    return sorted(votes, key=lambda start: (-votes[start], start))[:_SHORTLIST]


def _aligned_stretch(
    fragment_words: list[str], source_words: list[str], start: int
) -> tuple[float, str]:
    """Return the stretch of the source that lines up with the fragment, word for word.

    Comes with the share of words the two have in common, which is what ranks
    one candidate against another.
    """
    size = len(fragment_words)
    padding = max(_MIN_PADDING, size // 4)
    low = max(0, start - padding)
    window = source_words[low:max(low, start + size + padding)]
    matcher = difflib.SequenceMatcher(None, fragment_words, window, autojunk=False)
    blocks = [block for block in matcher.get_matching_blocks() if block.size]
    if not blocks:
        return 0.0, ""

    # Keep the consecutive matching blocks that explain the fragment best. A
    # lone common word matched far from the rest lowers the ratio and is left out.
    best_ratio, first, last = -1.0, 0, 0
    for i in range(len(blocks)):
        matched = 0
        for j in range(i, len(blocks)):
            matched += blocks[j].size
            covered = blocks[j].b + blocks[j].size - blocks[i].b
            ratio = 2 * matched / (size + covered)
            if ratio > best_ratio:
                best_ratio, first, last = ratio, i, j

    # Widen the stretch by the fragment words left unmatched at each end, so a
    # change at the edge of a quotation is shown next to what it replaced.
    head = blocks[first].a
    tail = size - (blocks[last].a + blocks[last].size)
    begin = max(0, low + blocks[first].b - head)
    end = min(len(source_words), low + blocks[last].b + blocks[last].size + tail)
    return best_ratio, " ".join(source_words[begin:end])
