"""Read documents and sources from disk as plain text."""

from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from functools import cached_property
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

from .normalize import normalize_with_joins

HTML_SUFFIXES = frozenset({".html", ".htm"})
SOURCE_SUFFIXES = frozenset({".txt", ".md", ".markdown"}) | HTML_SUFFIXES

# Words per run in the index used to locate the closest passage.
GRAM_SIZE = 3

_WHITESPACE = re.compile(r"\s+")

# What a word is made of where words are set apart by spaces: the letters of
# the alphabets that have capitals, and digits. Writing systems without
# capitals are left out on purpose: several of them run words together, and a
# quotation there may rightly begin between any two characters.
_WORD_CATEGORIES = frozenset({"Ll", "Lu", "Lt", "Nd"})

_SKIPPED_TAGS = frozenset({"script", "style"})
_CELL_TAGS = frozenset({"td", "th"})
_BLOCK_TAGS = frozenset(
    "address article aside blockquote br caption center dd details dialog div dl dt fieldset "
    "figcaption figure footer form h1 h2 h3 h4 h5 h6 header hgroup hr legend li main menu nav "
    "ol optgroup option p pre search section summary table tbody tfoot thead title tr ul".split()
)


class InputError(Exception):
    """A file named on the command line cannot be used."""


class _TextExtractor(HTMLParser):
    """Collect the text of a page: blocks on their own lines, table cells kept apart."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skipping = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in _SKIPPED_TAGS:
            self._skipping += 1
        elif tag in _CELL_TAGS:
            # Where the cell starts, not where it ends: its end tag is optional,
            # and a table written without it must not fuse neighbouring cells.
            self.parts.append(" | ")
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED_TAGS:
            self._skipping = max(0, self._skipping - 1)
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skipping:
            # A line break typed inside a paragraph is spacing, not a new block.
            self.parts.append(_WHITESPACE.sub(" ", data))


def html_to_text(markup: str) -> str:
    """Return the readable text of an HTML page, one block per line.

    Inline tags add nothing, so a word split by ``<b>`` stays one word. Block
    tags break the line, so the last word of a paragraph never fuses with the
    first word of the next.
    """
    extractor = _TextExtractor()
    extractor.feed(markup)
    extractor.close()
    lines = (" ".join(line.split()) for line in "".join(extractor.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def read_text(path: Path) -> str:
    """Read a document or a source as text, converting HTML by its suffix."""
    name = path.as_posix()
    if path.is_dir():
        raise InputError(f"{name}: is a folder, not a file")
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise InputError(
            f"{name}: not UTF-8 text (plain text, Markdown and HTML are read; "
            "a PDF or a word-processor file has to be converted to text first)"
        ) from None
    except OSError as error:
        raise InputError(f"{name}: {error.strerror or error}") from None
    return html_to_text(raw) if path.suffix.lower() in HTML_SUFFIXES else raw


def collect_source_paths(arguments: Iterable[str]) -> list[Path]:
    """Turn the ``--source`` arguments into a list of files, in a stable order.

    A file is taken as it is. A folder stands for every supported file under
    it, sorted by path so the order is the same on every operating system.
    """
    paths: list[Path] = []
    for argument in arguments:
        path = Path(argument)
        if path.is_dir():
            inside = _source_files_under(path)
            if not inside:
                kinds = ", ".join(sorted(SOURCE_SUFFIXES))
                raise InputError(f"{argument}: no source file in this folder ({kinds})")
            paths.extend(inside)
        elif path.is_file():
            paths.append(path)
        else:
            raise InputError(f"{argument}: no such file or folder")
    return list(dict.fromkeys(paths))


def _source_files_under(folder: Path) -> list[Path]:
    """Return the supported files under ``folder``, leaving hidden names out.

    A name that starts with a dot is tooling, not a source: version-control
    data, caches, virtual environments. Hidden folders are not even entered.
    """
    found: list[Path] = []
    for current, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if not name.startswith(".")]
        found.extend(
            Path(current, name)
            for name in files
            if not name.startswith(".") and Path(name).suffix.lower() in SOURCE_SUFFIXES
        )
    return sorted(found, key=lambda path: path.as_posix())


@dataclass
class Source:
    """One declared source: the name shown in reports and its normalized text."""

    name: str
    text: str
    # Positions in ``text`` of the marks that join one number or one word.
    joins: frozenset[int] = frozenset()

    @classmethod
    def from_text(cls, name: str, raw_text: str) -> Source:
        return cls(name, *normalize_with_joins(raw_text))

    def find(self, fragment: str, start: int = 0) -> int:
        """Return where ``fragment`` is in the text, at or after ``start``, or -1.

        Only a place where it begins and ends between words counts: "approved
        claims" is not in "unapproved claims", "exceed 18" is not in "exceed
        180", and "above 2" is not in "above 2,000".
        """
        position = self.text.find(fragment, start)
        while position >= 0 and (
            self._inside_word(position) or self._inside_word(position + len(fragment))
        ):
            position = self.text.find(fragment, position + 1)
        return position

    def whole_words_around(self, fragment: str) -> str | None:
        """Return the first stretch that holds ``fragment``, widened to whole words.

        Meant for a fragment that ``find`` refused: it shows the words or the
        numbers the quotation cut. None when the letters are not there at all.
        """
        position = self.text.find(fragment)
        if position < 0:
            return None
        begin, end = position, position + len(fragment)
        while self._inside_word(begin):
            begin -= 1
        while self._inside_word(end):
            end += 1
        return self.text[begin:end]

    def _inside_word(self, offset: int) -> bool:
        """True when the characters on both sides of ``offset`` are one word or number."""
        return 0 < offset < len(self.text) and self._in_word(offset - 1) and self._in_word(offset)

    def _in_word(self, index: int) -> bool:
        char = self.text[index]
        return index in self.joins or char == "_" or unicodedata.category(char) in _WORD_CATEGORIES

    @cached_property
    def words(self) -> list[str]:
        return self.text.split(" ") if self.text else []

    @cached_property
    def gram_positions(self) -> dict[tuple[str, ...], list[int]]:
        """Every run of ``GRAM_SIZE`` words, with the word positions where it starts.

        Built only when a quotation fails, and only once per source.
        """
        positions: dict[tuple[str, ...], list[int]] = {}
        words = self.words
        for index in range(len(words) - GRAM_SIZE + 1):
            positions.setdefault(tuple(words[index:index + GRAM_SIZE]), []).append(index)
        return positions
