"""Run the tool on the labelled set and compare what it says with the answer key."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from citation_verifier.sources import (
    SOURCE_SUFFIXES,
    InputError,
    Source,
    collect_source_paths,
    read_text,
)
from citation_verifier.verify import (
    ARTIFACT,
    BRACKETED,
    DEFAULT_MIN_LENGTH,
    FAIL,
    OK,
    SHORT,
    STATUSES,
    STITCHED,
    Result,
    check_document,
    count_statuses,
)

EXIT_OK = 0
EXIT_USAGE = 2

VERDICTS = ("faithful", "altered", "fabricated", "stitched", "misattributed", "not-a-citation")
WRONG = ("altered", "fabricated")
PARTS = ("tuning", "held-out")

# What the tool said about one quotation of the key. The first five are its own
# statuses for a quotation it read from mark to mark. The last two are for a
# quotation it did not read as one: ARTIFACT when it reported an artifact on a
# line of the quotation, UNSEEN when it reported nothing at all.
UNSEEN = "unseen"
OUTCOMES = (OK, BRACKETED, STITCHED, FAIL, SHORT, ARTIFACT, UNSEEN)
JUDGED = (OK, BRACKETED, STITCHED, FAIL)
# The two ways the tool lets a quotation pass. The second one lists it for a
# reviewer: the words it adds in square brackets were set aside, not compared.
PASSED = (OK, BRACKETED)

KEY_FILE = "answer_key.csv"
SECOND_REVIEW_FILE = "second_review.csv"
ADJUDICATION_FILE = "adjudication.csv"
CHANGES_FILE = "label_changes.csv"
REPORT_FILE = "report.txt"

# Between two words of a quotation the document may have spaces or a line
# break, and inside a block quote the break is followed by its marker.
_GAP = r"(?:[ \t]+|[ \t]*\n[ \t]*(?:>[ \t]*)?)"
_OPENING_MARKS = (
    '"\''
    "\N{LEFT DOUBLE QUOTATION MARK}\N{LEFT SINGLE QUOTATION MARK}"
    "\N{LEFT-POINTING DOUBLE ANGLE QUOTATION MARK}"
)
_CLOSING_MARKS = (
    '"\''
    "\N{RIGHT DOUBLE QUOTATION MARK}\N{RIGHT SINGLE QUOTATION MARK}"
    "\N{RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK}"
)


class SetError(Exception):
    """The labelled set cannot be used as it is."""


@dataclass(frozen=True)
class KeyRow:
    """One quotation of the answer key."""

    id: str
    part: str
    document: str
    line: int
    quotation: str
    verdict: str
    kind: str
    probe: str


@dataclass(frozen=True)
class Judged:
    """One quotation of the key with what the tool said about it."""

    row: KeyRow
    outcome: str

    @property
    def as_the_key(self) -> bool:
        """True when the tool said what the reviewer concluded.

        A misattributed quotation never counts: the tool checks a document
        against every source it is given and cannot know which one the
        document names.
        """
        verdict = self.row.verdict
        if verdict == "faithful":
            return self.outcome in PASSED
        if verdict in WRONG:
            return self.outcome == FAIL
        if verdict == "stitched":
            return self.outcome == STITCHED
        if verdict == "not-a-citation":
            return self.outcome not in (FAIL, STITCHED)
        return False


@dataclass(frozen=True)
class Rates:
    """The counts behind the three rates, for any group of quotations."""

    total: int
    as_the_key: int
    wrong: int
    wrong_judged: int
    wrong_fail: int
    faithful: int
    faithful_judged: int
    faithful_alarm: int
    faithful_bracketed: int
    short: int
    artifact: int
    unseen: int

    @property
    def not_judged(self) -> int:
        return self.short + self.artifact + self.unseen

    @classmethod
    def of(cls, judged: Iterable[Judged]) -> Rates:
        items = list(judged)
        wrong = [item for item in items if item.row.verdict in WRONG]
        faithful = [item for item in items if item.row.verdict == "faithful"]
        outcomes = Counter(item.outcome for item in items)
        return cls(
            total=len(items),
            as_the_key=sum(item.as_the_key for item in items),
            wrong=len(wrong),
            wrong_judged=sum(item.outcome in JUDGED for item in wrong),
            wrong_fail=sum(item.outcome == FAIL for item in wrong),
            faithful=len(faithful),
            faithful_judged=sum(item.outcome in JUDGED for item in faithful),
            # A faithful quotation reported as stitched is a false warning too.
            faithful_alarm=sum(item.outcome in (FAIL, STITCHED) for item in faithful),
            # One reported as bracketed passes, and is listed all the same: counted apart.
            faithful_bracketed=sum(item.outcome == BRACKETED for item in faithful),
            short=outcomes[SHORT],
            artifact=outcomes[ARTIFACT],
            unseen=outcomes[UNSEEN],
        )


@dataclass(frozen=True)
class SecondLabelling:
    """How the second labelling compares with the first, and what was decided."""

    total: int
    same: int
    # (first verdict, second verdict, decided verdict, how many), sorted.
    decisions: tuple[tuple[str, str, str, int], ...]


@dataclass(frozen=True)
class Measurement:
    judged: tuple[Judged, ...]
    # Results the tool judged that belong to no quotation of the key.
    outside: tuple[tuple[str, Result], ...]
    # The tool's own count over every document, artifacts included.
    tally: dict[str, int]
    cases: int
    documents: int
    sources: int
    second: SecondLabelling | None
    # (when, how many) for the labels changed after adjudication, sorted.
    changes: tuple[tuple[str, int], ...]


def measure(folder: Path) -> Measurement:
    """Run the tool on every case under ``folder`` and line it up with the key."""
    rows = load_key(folder)
    by_document: dict[str, list[KeyRow]] = {}
    for row in rows:
        by_document.setdefault(row.document, []).append(row)

    cases_folder = folder / "cases"
    case_folders = (
        sorted((path for path in cases_folder.iterdir() if (path / "sources").is_dir()), key=_name)
        if cases_folder.is_dir()
        else []
    )
    if not case_folders:
        raise SetError("cases: no case folder with a sources folder in it")

    outcomes: dict[str, str] = {}
    outside: list[tuple[str, Result]] = []
    everything: list[Result] = []
    documents = sources_read = 0
    for case in case_folders:
        source_paths = collect_source_paths([str(case / "sources")])
        sources = [
            Source.from_text(path.relative_to(folder).as_posix(), read_text(path))
            for path in source_paths
        ]
        sources_read += len(sources)
        for path in sorted(case.iterdir(), key=_name):
            if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
                continue
            documents += 1
            name = path.relative_to(cases_folder).as_posix()
            text = read_text(path)
            results = check_document(text, sources)
            everything.extend(results)
            spans = [(row, _span(text, row)) for row in by_document.pop(name, [])]
            matched, unmatched = _line_up(spans, results)
            outcomes.update(matched)
            outside.extend((name, result) for result in unmatched)
    if by_document:
        missing = sorted(by_document)[0]
        raise SetError(f"{KEY_FILE}: {by_document[missing][0].id}: no document cases/{missing}")

    return Measurement(
        judged=tuple(Judged(row, outcomes[row.id]) for row in rows),
        outside=tuple(outside),
        tally=count_statuses(everything),
        cases=len(case_folders),
        documents=documents,
        sources=sources_read,
        second=_second_labelling(folder, rows),
        changes=tuple(sorted(Counter(change["when"] for change in _changes(folder)).items())),
    )


def load_key(folder: Path) -> list[KeyRow]:
    """Read and validate the answer key of the set in ``folder``."""
    rows: list[KeyRow] = []
    seen: set[str] = set()
    columns = ("id", "part", "document", "line", "quotation", "verdict", "kind", "probe")
    for number, record in enumerate(_read_csv(folder / KEY_FILE, columns), start=2):
        where = f"{KEY_FILE} line {number}"
        identifier = record["id"]
        if not identifier:
            raise SetError(f"{where}: a row needs an id")
        if identifier in seen:
            raise SetError(f"{where}: the id {identifier} is used twice")
        seen.add(identifier)
        if record["verdict"] not in VERDICTS:
            raise SetError(f"{where}: {identifier}: unknown verdict '{record['verdict']}'")
        if record["part"] not in PARTS:
            raise SetError(f"{where}: {identifier}: unknown part '{record['part']}'")
        if not record["line"].isdecimal() or int(record["line"]) < 1:
            raise SetError(f"{where}: {identifier}: the line must be a whole number, 1 or more")
        if not record["quotation"]:
            raise SetError(f"{where}: {identifier}: the quotation is empty")
        rows.append(
            KeyRow(
                id=identifier,
                part=record["part"],
                document=record["document"],
                line=int(record["line"]),
                quotation=record["quotation"],
                verdict=record["verdict"],
                kind=record["kind"],
                probe=record["probe"],
            )
        )
    if not rows:
        raise SetError(f"{KEY_FILE}: no quotation in the key")
    return rows


def _read_csv(path: Path, columns: Sequence[str]) -> list[dict[str, str]]:
    """Read a CSV file of the set, with the columns it must have."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            missing = [column for column in columns if column not in (reader.fieldnames or [])]
            if missing:
                raise SetError(f"{path.name}: column missing: {', '.join(missing)}")
            return [
                {column: (record.get(column) or "").strip() for column in columns}
                for record in reader
            ]
    except UnicodeDecodeError:
        raise SetError(f"{path.name}: not UTF-8 text") from None
    except OSError as error:
        raise SetError(f"{path.name}: {error.strerror or error}") from None


def _name(path: Path) -> str:
    return path.name


def _collapse(text: str) -> str:
    return " ".join(text.split())


def _span(text: str, row: KeyRow) -> tuple[int, int]:
    """Return the first and the last line of a quotation of the key in its document.

    The quotation must open on the line the key gives, between quotation marks
    or in a block quote, and only once: a key that points at the wrong place
    would measure the wrong thing.
    """
    pattern = re.compile(_GAP.join(re.escape(word) for word in row.quotation.split()))
    found = []
    for match in pattern.finditer(text):
        first = text.count("\n", 0, match.start()) + 1
        if first == row.line and _is_quoted(text, match):
            found.append((first, text.count("\n", 0, match.end()) + 1))
    if len(found) != 1:
        problem = "not found" if not found else "found more than once"
        raise SetError(
            f"{KEY_FILE}: {row.id}: quotation {problem} at line {row.line} of cases/{row.document}"
        )
    return found[0]


def _is_quoted(text: str, match: re.Match) -> bool:
    line_start = text.rfind("\n", 0, match.start()) + 1
    if text[line_start:match.start()].strip() == ">":
        return True
    before = text[match.start() - 1:match.start()]
    after = text[match.end():match.end() + 1]
    return bool(before) and before in _OPENING_MARKS and bool(after) and after in _CLOSING_MARKS


def _line_up(
    spans: Sequence[tuple[KeyRow, tuple[int, int]]], results: Sequence[Result]
) -> tuple[dict[str, str], list[Result]]:
    """Give every quotation of the key its outcome, from the results of its document.

    Returns the outcomes by id, and the results the tool judged that belong to
    no quotation of the key.
    """
    read = [(index, result) for index, result in enumerate(results) if result.status != ARTIFACT]
    artifact_lines = {result.line for result in results if result.status == ARTIFACT}
    taken: set[int] = set()
    outcomes: dict[str, str] = {}

    # First the quotations the tool read from mark to mark, so that none of
    # them is taken for a piece of a neighbour on the same line.
    for row, (first, _) in spans:
        wanted = _collapse(row.quotation)
        for index, result in read:
            if index not in taken and result.line == first and _collapse(result.text) == wanted:
                taken.add(index)
                outcomes[row.id] = result.status
                break

    for row, (first, last) in spans:
        if row.id in outcomes:
            continue
        # The tool read pieces of it at most: a stray mark split it, or it
        # was left open at the end of a line and never joined, or its marks
        # are of a kind the tool skips.
        wanted = _collapse(row.quotation)
        pieces = [
            (index, result)
            for index, result in read
            if index not in taken and first <= result.line <= last and _collapse(result.text) in wanted
        ]
        taken.update(index for index, _ in pieces)
        if any(result.status == FAIL for _, result in pieces):
            # A fail on a piece is a fail the reader of the report sees.
            outcomes[row.id] = FAIL
        elif any(line in artifact_lines for line in range(first, last + 1)):
            outcomes[row.id] = ARTIFACT
        else:
            outcomes[row.id] = UNSEEN

    return outcomes, [result for index, result in read if index not in taken]


def _changes(folder: Path) -> list[dict[str, str]]:
    path = folder / CHANGES_FILE
    if not path.is_file():
        return []
    changes = _read_csv(path, ("id", "when", "was", "now", "reason"))
    for change in changes:
        if change["was"] not in VERDICTS or change["now"] not in VERDICTS:
            raise SetError(f"{CHANGES_FILE}: {change['id']}: unknown verdict")
    return changes


def _second_labelling(folder: Path, rows: Sequence[KeyRow]) -> SecondLabelling | None:
    """Compare the second labelling with the first, as it stood before any change."""
    if not (folder / SECOND_REVIEW_FILE).is_file():
        return None
    second = {
        record["id"]: record["verdict"]
        for record in _read_csv(folder / SECOND_REVIEW_FILE, ("id", "verdict"))
    }
    for identifier, verdict in second.items():
        if verdict not in VERDICTS:
            raise SetError(f"{SECOND_REVIEW_FILE}: {identifier}: unknown verdict '{verdict}'")
    if set(second) != {row.id for row in rows}:
        raise SetError(f"{SECOND_REVIEW_FILE}: its ids are not the ids of {KEY_FILE}")

    # The label a quotation had after adjudication: what the key says now,
    # unless it changed later.
    settled = {row.id: row.verdict for row in rows}
    for change in reversed(_changes(folder)):
        if change["id"] in settled:
            settled[change["id"]] = change["was"]

    decisions: Counter = Counter()
    decided_ids: set[str] = set()
    if (folder / ADJUDICATION_FILE).is_file():
        for record in _read_csv(folder / ADJUDICATION_FILE, ("id", "first", "second", "decided")):
            identifier = record["id"]
            where = f"{ADJUDICATION_FILE}: {identifier}"
            if identifier not in second or identifier in decided_ids:
                raise SetError(f"{where}: unknown id, or an id decided twice")
            if record["second"] != second[identifier] or record["first"] == record["second"]:
                raise SetError(f"{where}: does not match {SECOND_REVIEW_FILE}")
            if record["first"] not in VERDICTS or record["decided"] != settled[identifier]:
                raise SetError(f"{where}: the decision is not the label in {KEY_FILE}")
            decided_ids.add(identifier)
            decisions[(record["first"], record["second"], record["decided"])] += 1
    undecided = sorted(
        identifier
        for identifier, verdict in second.items()
        if identifier not in decided_ids and verdict != settled[identifier]
    )
    if undecided:
        raise SetError(
            f"{ADJUDICATION_FILE}: {undecided[0]}: the two labellings differ and no decision is recorded"
        )
    return SecondLabelling(
        total=len(second),
        same=len(second) - len(decided_ids),
        decisions=tuple((*key, count) for key, count in sorted(decisions.items())),
    )


def render(measurement: Measurement, details: bool = False) -> list[str]:
    """Return the report: plain ASCII, the same text for the same set."""
    judged = measurement.judged
    rates = Rates.of(judged)
    lines = [
        f"Labelled set: {measurement.cases} cases, {measurement.documents} documents, "
        f"{measurement.sources} sources, {len(judged)} quotations",
        f"Minimum length: {DEFAULT_MIN_LENGTH} characters (the default of the tool)",
    ]

    lines += ["", "THE SET"]
    table = [["verdict", "all", *PARTS]]
    for verdict in VERDICTS:
        of_verdict = [item for item in judged if item.row.verdict == verdict]
        table.append([verdict, len(of_verdict), *(_count_part(of_verdict, part) for part in PARTS)])
    table.append(["all", len(judged), *(_count_part(judged, part) for part in PARTS)])
    lines += _table(table)

    lines += ["", "WHAT THE TOOL SAID", "  rows: the answer key; columns: the tool"]
    table = [["verdict", *OUTCOMES, "all"]]
    for verdict in VERDICTS:
        counts = Counter(item.outcome for item in judged if item.row.verdict == verdict)
        table.append([verdict, *(counts[outcome] for outcome in OUTCOMES), sum(counts.values())])
    counts = Counter(item.outcome for item in judged)
    table.append(["all", *(counts[outcome] for outcome in OUTCOMES), len(judged)])
    lines += _table(table)
    lines += [
        "  ok, bracketed, stitched, fail: the tool read the quotation and judged it",
        "  bracketed: it passes once the words it adds in square brackets are set aside",
        "  short: read, and set aside as too short to check",
        "  artifact: not read as one quotation; an artifact reported on its line",
        "  unseen: not read as one quotation; nothing reported",
    ]

    lines += [
        "",
        "JUDGED AS THE KEY",
        f"  {_share(rates.as_the_key, rates.total)}",
        "  faithful as ok or bracketed; altered and fabricated as fail; stitched as",
        "  stitched; not-a-citation as anything but fail or stitched. A misattributed",
        "  quotation never counts: the tool cannot know which source a document names.",
    ]

    lines += [
        "",
        "RATES",
        "  detection: wrong quotations (altered or fabricated) reported as fail",
        f"    {_share(rates.wrong_fail, rates.wrong)} of all wrong quotations",
        f"    {_share(rates.wrong_fail, rates.wrong_judged)} of the wrong quotations the tool judged",
        "  false alarms: faithful quotations reported as fail or stitched",
        f"    {_share(rates.faithful_alarm, rates.faithful_judged)} of the faithful quotations the tool judged",
        f"    {_share(rates.faithful_alarm, rates.faithful)} of all faithful quotations",
    ]
    if rates.faithful_judged and not rates.faithful_alarm:
        limit = 100 * 3 / rates.faithful_judged
        lines.append(
            f"    none in {rates.faithful_judged} supports \"below {limit:.1f}%\" (3 in "
            f"{rates.faithful_judged}), not \"never\""
        )
    lines += [
        "  bracketed: faithful quotations that pass once their bracketed words are set aside",
        f"    {_share(rates.faithful_bracketed, rates.faithful_judged)} of the faithful quotations the tool judged",
        "    no false alarm, since they pass; the tool still lists each one for a reviewer",
    ]
    wrong_left = rates.wrong - rates.wrong_judged
    faithful_left = rates.faithful - rates.faithful_judged
    lines += [
        "  not judged: quotations left as short, artifact or unseen",
        f"    {_share(rates.not_judged, rates.total)} of all quotations: "
        f"short {rates.short}, artifact {rates.artifact}, unseen {rates.unseen}",
        f"    {_share(wrong_left, rates.wrong)} of the wrong quotations, "
        f"{_share(faithful_left, rates.faithful)} of the faithful ones",
    ]

    lines += ["", "BY PART", "  the same rates, on the bases least favourable to the tool"]
    by_part = [Rates.of(item for item in judged if item.row.part == part) for part in PARTS]
    lines += _table(
        [
            ["", *PARTS],
            ["detection", *(_share(part.wrong_fail, part.wrong) for part in by_part)],
            ["false alarms", *(_share(part.faithful_alarm, part.faithful_judged) for part in by_part)],
            ["bracketed", *(_share(part.faithful_bracketed, part.faithful_judged) for part in by_part)],
            ["not judged", *(_share(part.not_judged, part.total) for part in by_part)],
            ["as the key", *(_share(part.as_the_key, part.total) for part in by_part)],
        ]
    )

    lines += ["", "BY PROBE", "  what a quotation was built to test; \"-\" for none"]
    table = [["probe", "rows", "as the key", "the tool said"]]
    for probe in sorted({item.row.probe for item in judged}):
        of_probe = [item for item in judged if item.row.probe == probe]
        table.append(
            [probe or "-", len(of_probe), sum(item.as_the_key for item in of_probe), _said(of_probe)]
        )
    lines += _table(table, left=(0, 3))

    lines += ["", "WRONG QUOTATIONS BY KIND"]
    table = [["kind", "rows", FAIL, OK, BRACKETED, STITCHED, "not judged"]]
    wrong = [item for item in judged if item.row.verdict in WRONG]
    for kind in sorted({item.row.kind for item in wrong}):
        counts = Counter(item.outcome for item in wrong if item.row.kind == kind)
        total = sum(counts.values())
        left = total - sum(counts[outcome] for outcome in JUDGED)
        table.append(
            [kind, total, counts[FAIL], counts[OK], counts[BRACKETED], counts[STITCHED], left]
        )
    lines += _table(table)

    failed = Counter(item.row.verdict for item in judged if item.outcome == FAIL)
    outside_fail = sum(result.status == FAIL for _, result in measurement.outside)
    lines += ["", "WHAT A FAIL POINTS AT", f"  quotations reported as fail: {sum(failed.values())}"]
    lines += _table(
        [
            ["altered or fabricated", sum(failed[verdict] for verdict in WRONG)],
            *([verdict, failed[verdict]] for verdict in VERDICTS if verdict not in WRONG),
        ],
        indent=4,
    )
    lines.append(f"  fail on text that is no quotation of the key: {outside_fail}")

    tally = ", ".join(f"{status} {measurement.tally[status]}" for status in STATUSES)
    lines += [
        "",
        "THE TOOL'S OWN COUNT",
        f"  {tally}",
        "  what its report prints over the documents. It counts pairs of marks and",
        "  lines set aside, which are not always quotations of the key.",
        f"  results that are no quotation of the key and no piece of one: {len(measurement.outside)}",
    ]

    if measurement.second is not None:
        second = measurement.second
        lines += [
            "",
            "SECOND LABELLING",
            f"  same verdict as the first labelling: {_share(second.same, second.total)}",
        ]
        if second.decisions:
            lines.append("  where they differed, first / second -> decided:")
            lines += _table(
                [[f"{first} / {other} -> {decided}", count] for first, other, decided, count in second.decisions],
                indent=4,
            )
    changed = ", ".join(f"{when} {count}" for when, count in measurement.changes) or "none"
    lines += ["", "LABELS CHANGED AFTER ADJUDICATION", f"  {changed}"]

    lines += [
        "",
        "NOTE",
        "  The set is constructed: its documents, its sources and its answer key were",
        "  written for this repository. The counts describe the tool on this set. They",
        "  are not an estimate for other texts.",
    ]

    if details:
        lines += ["", "EVERY QUOTATION", "  \"NO\" marks a quotation the tool did not judge as the key"]
        table = [["id", "verdict", "the tool", "", "kind", "probe"]]
        for item in judged:
            row = item.row
            mark = "" if item.as_the_key else "NO"
            table.append([row.id, row.verdict, item.outcome, mark, row.kind, row.probe or "-"])
        lines += _table(table, left=(0, 1, 2, 3, 4, 5))
        if measurement.outside:
            lines += ["", "JUDGED RESULTS OUTSIDE THE KEY"]
            lines += [
                f"  cases/{name} line {result.line}: {result.status}"
                for name, result in measurement.outside
            ]
    return lines


def _count_part(judged: Iterable[Judged], part: str) -> int:
    return sum(item.row.part == part for item in judged)


def _share(count: int, base: int) -> str:
    if not base:
        return f"{count} of {base}"
    return f"{count} of {base} ({100 * count / base:.1f}%)"


def _said(judged: Sequence[Judged]) -> str:
    counts = Counter(item.outcome for item in judged)
    return ", ".join(f"{outcome} {counts[outcome]}" for outcome in OUTCOMES if counts[outcome])


def _table(rows: Sequence[Sequence[object]], left: Sequence[int] = (0,), indent: int = 2) -> list[str]:
    """Lay rows out in columns: text to the left, counts to the right."""
    cells = [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[column]) for row in cells) for column in range(len(cells[0]))]
    lines = []
    for row in cells:
        laid = [
            cell.ljust(width) if column in left else cell.rjust(width)
            for column, (cell, width) in enumerate(zip(row, widths))
        ]
        lines.append((" " * indent + "  ".join(laid)).rstrip())
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m evaluation",
        description=(
            "Run the tool on the labelled set and count how often it says what the "
            "answer key says. The same set always gives the same report."
        ),
    )
    parser.add_argument(
        "--details", action="store_true", help="add one line per quotation of the key"
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help=f"also write the report, without the details, to {REPORT_FILE} in the set folder",
    )
    parser.add_argument(
        "--set",
        dest="folder",
        type=Path,
        default=Path(__file__).resolve().parent,
        metavar="FOLDER",
        help="folder of a labelled set (default: the one shipped with the repository)",
    )
    options = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        measurement = measure(options.folder)
    except (SetError, InputError) as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return EXIT_USAGE
    print("\n".join(render(measurement, details=options.details)))
    if options.save:
        # Written with the same line ending everywhere, so that the file does
        # not change from one operating system to another.
        with (options.folder / REPORT_FILE).open("w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(render(measurement)) + "\n")
    return EXIT_OK
