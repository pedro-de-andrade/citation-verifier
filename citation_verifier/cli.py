"""Command line: check documents against declared sources and print a report."""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path
from typing import Sequence

from . import __version__
from .extract import MAX_LINES
from .sources import InputError, Source, collect_source_paths, expand_patterns, read_text
from .verify import (
    ARTIFACT,
    BRACKETED,
    DEFAULT_MIN_LENGTH,
    FAIL,
    MEANINGS,
    STATUSES,
    STITCHED,
    Result,
    check_document,
    count_statuses,
)

EXIT_OK = 0
EXIT_FAILED = 1  # only with --strict
EXIT_USAGE = 2

# The two ways to start the tool. Each one is called by its own name in its
# usage line, its example and its error messages.
COMMAND = "citation-verifier"  # the command the package installs (pyproject.toml)
MODULE = "python -m citation_verifier"  # works from a clone, with nothing installed

_DESCRIPTION = (
    "Check that every quoted passage in a document exists, word for word, in the "
    "sources it is checked against. Plain text comparison: the same input always "
    "gives the same result."
)
_AFTER_THE_LEGEND = (
    f"A quotation may run over a line break, inside one paragraph and over {MAX_LINES} lines "
    "at most. It is checked in fragments: it is split at its omission marks (...). "
    "Only fail makes --strict exit with code 1."
)
# The description and the legend are laid out here, not by the terminal, so
# that the legend keeps its columns.
_HELP_WIDTH = 79

_QUOTE_WIDTH = 100
_INDENT = " " * 12


def main(argv: Sequence[str] | None = None, prog: str = COMMAND) -> int:
    """Run the check and return the exit code. ``prog`` is the name the help calls the tool by."""
    parser = _parser(prog)
    options = parser.parse_args(argv)
    _write_utf8()
    try:
        source_names, reports = _run(options)
    except InputError as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return EXIT_USAGE

    if options.json:
        print(_as_json(source_names, reports, options.min_length))
    else:
        print("\n".join(_as_text(reports, summary_only=options.summary)))

    failed = any(result.status == FAIL for _, results in reports for result in results)
    return EXIT_FAILED if options.strict and failed else EXIT_OK


def _parser(prog: str = COMMAND) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        # Written out so that documents come first: everything after --source
        # is read as a source.
        usage=(
            "%(prog)s DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]\n"
            "       [--strict] [--min-length N] [--summary | --json]"
        ),
        description=textwrap.fill(_DESCRIPTION, _HELP_WIDTH),
        epilog=_legend(prog),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "documents",
        nargs="+",
        metavar="DOCUMENT",
        help="document to check; a pattern such as *.md stands for the files it matches",
    )
    parser.add_argument(
        "--source",
        "-s",
        nargs="+",
        action="extend",
        required=True,
        metavar="PATH",
        help="source file, or folder of source files (.txt, .md, .markdown, .html, .htm)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit with code 1 when a quotation fails (default: report and exit with code 0)",
    )
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        default=DEFAULT_MIN_LENGTH,
        metavar="N",
        help=(
            "a quotation is judged only when one of its fragments has N characters or more "
            f"after normalization (default: {DEFAULT_MIN_LENGTH}); lowering it is not the way "
            "to fix a false alarm"
        ),
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--summary", action="store_true", help="print one line per document")
    output.add_argument("--json", action="store_true", help="print the full result as JSON")
    parser.add_argument("--version", action="version", version=f"citation-verifier {__version__}")
    return parser


def _legend(prog: str) -> str:
    """Return what the help text says after the options: the six statuses and an example."""
    lines = ["statuses, as the report counts them:"]
    for status in STATUSES:
        lines.append(
            textwrap.fill(
                MEANINGS[status],
                _HELP_WIDTH,
                initial_indent=f"  {status:<11}",
                subsequent_indent=" " * 13,
            )
        )
    lines += ["", textwrap.fill(_AFTER_THE_LEGEND, _HELP_WIDTH)]
    lines += ["", f"example: {prog} report.md --source policy.md pages/"]
    return "\n".join(lines)


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number < 1:
        raise argparse.ArgumentTypeError("must be a whole number, 1 or more")
    return number


def _write_utf8() -> None:
    """Make the report UTF-8 on every system, also when it is piped to a file.

    A file name the system could not decode is printed with escapes instead of
    stopping the report halfway.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="backslashreplace")


def _run(options: argparse.Namespace) -> tuple[list[str], list[tuple[str, list[Result]]]]:
    loaded = [
        (path.resolve(), Source.from_text(path.as_posix(), read_text(path)))
        for path in collect_source_paths(options.source)
    ]
    reports = []
    for argument in expand_patterns(options.documents):
        path = Path(argument)
        text = read_text(path)
        # A document is never its own source: every quotation would match itself.
        own = path.resolve()
        sources = [source for resolved, source in loaded if resolved != own]
        if not sources:
            raise InputError(f"{argument}: no source left to check it against")
        reports.append((path.as_posix(), check_document(text, sources, options.min_length)))
    return [source.name for _, source in loaded], reports


def _as_json(source_names: list[str], reports: list[tuple[str, list[Result]]], min_length: int) -> str:
    payload = {
        "min_length": min_length,
        "sources": source_names,
        "documents": [
            {
                "document": name,
                "counts": {"quotes": len(results), **count_statuses(results)},
                "quotes": [result.to_dict() for result in results],
            }
            for name, results in reports
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _as_text(reports: list[tuple[str, list[Result]]], summary_only: bool) -> list[str]:
    lines: list[str] = []
    for name, results in reports:
        lines.append(f"{name}: {_tally(results)}")
        if not summary_only:
            for result in results:
                lines.extend(_details(result))
    if len(reports) > 1:
        everything = [result for _, results in reports for result in results]
        lines.append(f"TOTAL {len(reports)} documents: {_tally(everything)}")
    return lines


def _tally(results: list[Result]) -> str:
    counts = count_statuses(results)
    noun = "quoted passage" if len(results) == 1 else "quoted passages"
    breakdown = ", ".join(f"{status} {counts[status]}" for status in STATUSES)
    return f"{len(results)} {noun} ({breakdown})"


def _details(result: Result) -> list[str]:
    """Return the report lines for a result that deserves a reviewer's eye."""
    label = f"  {result.status.upper():<10}"
    quoted = f'line {result.line}: "{_shorten(result.text)}"'
    if result.status == FAIL:
        if result.fragments_checked > 1:
            quoted += f"  [{result.fragments_missing} of {result.fragments_checked} fragments missing]"
        # "not found" and "closest" start in the same column, so the eye can
        # compare the two lines word by word.
        lines = [label + quoted, f"{_INDENT}not found: {result.not_found}"]
        if result.closest is None:
            lines.append(
                f"{_INDENT}closest:   none (no run of three words from it appears in the sources)"
            )
        else:
            lines.append(f"{_INDENT}closest:   {result.closest.text}")
            where = f"score {result.closest.score:.2f} in {result.closest.source}"
            if result.closest.inside_word:
                where += " (the quotation begins or ends inside a word or a number)"
            lines.append(f"{_INDENT}           {where}")
        return lines
    if result.status == BRACKETED:
        # The words in brackets were not compared: the reviewer reads them here.
        without = _listed([f"[{added}]" for added in result.set_aside])
        where = f"found without {without}, which {result.found_in[0]} uses near the passage"
        return [label + quoted, _INDENT + where]
    if result.status == STITCHED:
        if len(result.found_in) == 1:
            where = f"fragments found in {result.found_in[0]}, but not in the order quoted"
        else:
            where = "fragments found in different sources: " + ", ".join(result.found_in)
        return [label + quoted, _INDENT + where]
    if result.status == ARTIFACT:
        return [f"{label}line {result.line}: {result.reason}: {_shorten(result.text)}"]
    return []


def _listed(items: Sequence[str]) -> str:
    """Return the items as "a", "a and b" or "a, b and c"."""
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _shorten(text: str) -> str:
    if len(text) <= _QUOTE_WIDTH:
        return text
    return text[:_QUOTE_WIDTH - 3].rstrip() + "..."
