"""Read documents and sources from disk as plain text."""

from __future__ import annotations

import glob
import os
import re
import unicodedata
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from functools import cached_property
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

from .normalize import normalize_source

HTML_SUFFIXES = frozenset({".html", ".htm"})
SOURCE_SUFFIXES = frozenset({".txt", ".md", ".markdown"}) | HTML_SUFFIXES

# Words per run in the index used to locate the closest passage.
GRAM_SIZE = 3

# What makes an argument of the command line a pattern, when it names nothing
# that exists.
_PATTERN_MARKS = frozenset("*?[")

_WHITESPACE = re.compile(r"\s+")
_HYPHEN = re.compile("-")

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

# Raised text, "<sup>", that is the number of a note: a whole number of up to
# three digits, bare or in square brackets.
_NOTE_NUMBER = re.compile(r"\d{1,3}")
_NOTE_NUMBER_IN_BRACKETS = re.compile(r"\[\s*\d{1,3}\s*\]")
_LETTERS_AT_THE_END = re.compile(r"[^\W\d_]+\Z")
# A bare raised number right after fewer letters than this is an exponent on a
# unit or a variable: "m2", "km2", "x2".
_SHORTEST_WORD_BEFORE_A_NOTE = 3
# Raised text longer than this is not a note number and is given back at once,
# so a tag that was never closed holds back a few characters at most.
_LONGEST_NOTE_MARK = 8
# How much of the text before raised text is kept to tell what it follows.
_TAIL = 16


class InputError(Exception):
    """A file named on the command line cannot be used."""


class _TextExtractor(HTMLParser):
    """Collect the text of a page: blocks on their own lines, table cells kept apart."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skipping = 0
        # The text of a "<sup>" that is still open; None outside one.
        self._raised: list[str] | None = None
        # The end of the text collected since the last block or cell began.
        self._before = ""

    def close(self) -> None:
        super().close()
        self._give_back_raised()

    def parse_marked_section(self, i: int, report: int = 1) -> int:
        """Skip a "<![...]>" section that the reader of an older Python stops at.

        Python 3.11.9 and 3.12.10, for two, send every "<![" to this step of
        the standard library, which raises an error when the section has a
        keyword it does not know, or none. Later releases do not come here:
        they skip such a section as a comment that ends at the next ">", as
        the HTML standard says. So does this, on any release.
        """
        try:
            return super().parse_marked_section(i, report)
        except AssertionError:
            return self.parse_bogus_comment(i)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in _SKIPPED_TAGS:
            self._skipping += 1
        elif tag in _CELL_TAGS:
            # Where the cell starts, not where it ends: its end tag is optional,
            # and a table written without it must not fuse neighbouring cells.
            self._break(" | ")
        elif tag in _BLOCK_TAGS:
            self._break("\n")
        elif tag == "sup" and not self._skipping:
            self._give_back_raised()
            self._raised = []

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED_TAGS:
            self._skipping = max(0, self._skipping - 1)
        elif tag in _BLOCK_TAGS:
            self._break("\n")
        elif tag == "sup" and self._raised is not None:
            raised, self._raised = "".join(self._raised), None
            if not _is_note_number(raised.strip(), self._before):
                self._add(raised)

    def handle_data(self, data: str) -> None:
        if self._skipping:
            return
        # A line break typed inside a paragraph is spacing, not a new block.
        text = _WHITESPACE.sub(" ", data)
        if self._raised is None:
            self._add(text)
        else:
            self._raised.append(text)
            if sum(map(len, self._raised)) > _LONGEST_NOTE_MARK:
                self._give_back_raised()

    def _add(self, text: str) -> None:
        self.parts.append(text)
        self._before = (self._before + text)[-_TAIL:]

    def _break(self, mark: str) -> None:
        """End the block or the cell being read: raised text left open ends with it."""
        self._give_back_raised()
        self.parts.append(mark)
        self._before = ""

    def _give_back_raised(self) -> None:
        """Put raised text that was being held back into the page text, as it is."""
        if self._raised is not None:
            raised, self._raised = "".join(self._raised), None
            self._add(raised)


def _is_note_number(raised: str, before: str) -> bool:
    """True when raised text is the number of a note, not part of what the page says.

    A number in square brackets always is. A bare number is one after a word,
    after punctuation, or where a block begins. After a digit, or after one or
    two letters, it is read as an exponent and stays in the text: "10" raised
    to "3", "m2", "km2", "x2".
    """
    if _NOTE_NUMBER_IN_BRACKETS.fullmatch(raised):
        return True
    if not _NOTE_NUMBER.fullmatch(raised):
        return False
    before = before.rstrip()
    if not before:
        return True
    if before[-1].isdigit():
        return False
    letters = _LETTERS_AT_THE_END.search(before)
    return letters is None or len(letters.group()) >= _SHORTEST_WORD_BEFORE_A_NOTE


def html_to_text(markup: str) -> str:
    """Return the readable text of an HTML page, one block per line.

    Inline tags add nothing, so a word split by ``<b>`` stays one word. Block
    tags break the line, so the last word of a paragraph never fuses with the
    first word of the next. A raised note number is left out: the tag is what
    tells it from the digits of the sentence.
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
            f"{name}: not UTF-8 text (plain text, Markdown and HTML are read; a text file in "
            "another encoding has to be saved again as UTF-8, and a PDF or a word-processor "
            "file has to be converted to text first)"
        ) from None
    except FileNotFoundError:
        # Said as for a missing source (collect_source_paths), not in the words
        # of the operating system. A document is a file, never a folder.
        raise InputError(f"{name}: no such file") from None
    except OSError as error:
        raise InputError(f"{name}: {error.strerror or error}") from None
    if path.suffix.lower() not in HTML_SUFFIXES:
        return raw
    try:
        return html_to_text(raw)
    except AssertionError as error:
        # How the reader of the standard library gives up on a page. Nothing
        # else is caught: any other error here would be a defect of the tool.
        reason = " ".join(str(error).split()) or "it gives no reason"
        raise InputError(f"{name}: not HTML that this version of Python can read ({reason})") from None


def expand_patterns(arguments: Iterable[str], what: str = "file") -> list[str]:
    """Replace each pattern among the arguments by the paths it matches.

    Most shells expand ``*.md`` before the tool starts. The ones of Windows do
    not: there the pattern arrives as it was typed. So the tool expands it,
    and the same command line reads the same files on every system: ``*`` and
    ``?`` inside a name, ``[...]`` for one character of a set, ``**`` for any
    number of folders. Names that start with a dot are matched only by a
    pattern that writes the dot. The paths come sorted and written with
    forward slashes, the way the report names a file, and each one is then
    read as if it had been typed.

    An argument that names a file or a folder is never read as a pattern,
    whatever characters it has.
    """
    expanded: list[str] = []
    for argument in arguments:
        if not _PATTERN_MARKS.intersection(argument) or os.path.lexists(argument):
            expanded.append(argument)
            continue
        matched = sorted(Path(found).as_posix() for found in glob.glob(argument, recursive=True))
        if not matched:
            raise InputError(f"{argument}: no {what} matches this pattern")
        expanded.extend(matched)
    return expanded


def collect_source_paths(arguments: Iterable[str]) -> list[Path]:
    """Turn the ``--source`` arguments into a list of files, in a stable order.

    A file is taken as it is. A folder stands for every supported file under
    it, sorted by path so the order is the same on every operating system. A
    pattern stands for the files and the folders it matches.
    """
    paths: list[Path] = []
    for argument in expand_patterns(arguments, "file or folder"):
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
    # Positions in ``text`` where a word was divided by a hyphen at the end of
    # a line. The text holds the word in one piece, without that hyphen.
    line_hyphens: frozenset[int] = frozenset()

    @classmethod
    def from_text(cls, name: str, raw_text: str) -> Source:
        return cls(name, *normalize_source(raw_text))

    def find(self, fragment: str, start: int = 0) -> int:
        """Return where ``fragment`` begins in the text, at or after ``start``, or -1."""
        span = self.find_span(fragment, start)
        return -1 if span is None else span[0]

    def find_span(self, fragment: str, start: int = 0) -> tuple[int, int] | None:
        """Return where ``fragment`` begins and ends in the text, at or after ``start``.

        Only a place where it begins and ends between words counts: "approved
        claims" is not in "unapproved claims", "exceed 18" is not in "exceed
        180", and "above 2" is not in "above 2,000".

        Where a word was divided at the end of a line, a hyphen of the fragment
        may stand in that place or not: "fork-lift" and "forklift" are both
        found in "fork-" followed by "lift" on the next line. The end is then
        not always ``len(fragment)`` after the beginning. None when the
        fragment is not there.
        """
        if self.line_hyphens and "-" in fragment.strip("-"):
            return self._find_across_line_hyphens(fragment, start)
        position = self.text.find(fragment, start)
        while position >= 0 and (
            self._inside_word(position) or self._inside_word(position + len(fragment))
        ):
            position = self.text.find(fragment, position + 1)
        return None if position < 0 else (position, position + len(fragment))

    def _find_across_line_hyphens(self, fragment: str, start: int) -> tuple[int, int] | None:
        """``find_span`` for a fragment with a hyphen, in a text that lost some at line ends.

        The candidates are the places where the fragment is found once hyphens
        are left out of both sides. Each one is then read against the text as
        it is, character by character.
        """
        bare, hyphens, shifts = self._without_hyphens
        wanted = fragment.replace("-", "")
        leading = len(fragment) - len(fragment.lstrip("-"))
        # Offsets in ``bare`` count the characters that are not hyphens.
        at = bare.find(wanted, start - bisect_left(hyphens, start))
        while at >= 0:
            begin = at + bisect_right(shifts, at) - leading
            if begin >= start:
                end = self._end_of(fragment, begin)
                if end >= 0 and not self._inside_word(begin) and not self._inside_word(end):
                    return begin, end
            at = bare.find(wanted, at + 1)
        return None

    def _end_of(self, fragment: str, begin: int) -> int:
        """Return where ``fragment`` ends when it is read from ``begin``, or -1.

        A hyphen of the fragment matches a hyphen of the text, or nothing at
        all where a line of the source ended in one: one hyphen for each such
        place, not a run of them.
        """
        text, position, skipped = self.text, begin, -1
        for char in fragment:
            if position < len(text) and text[position] == char:
                position += 1
            elif char == "-" and position in self.line_hyphens and position != skipped:
                skipped = position
            else:
                return -1
        return position

    @cached_property
    def _without_hyphens(self) -> tuple[str, list[int], list[int]]:
        """The text with every hyphen left out, and what maps a place in it back.

        The second value holds where the hyphens are in ``text``. The third
        holds, for each of them, how many other characters come before it:
        counting those at or below an offset of the bare text tells how many
        hyphens come before the same place in ``text``. Built only when a
        fragment with a hyphen meets a source with hyphens at its line ends.
        """
        hyphens = [match.start() for match in _HYPHEN.finditer(self.text)]
        shifts = [position - count for count, position in enumerate(hyphens)]
        return self.text.replace("-", ""), hyphens, shifts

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
