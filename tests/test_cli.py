"""The command line, end to end, on the examples shipped with the repository."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from citation_verifier.cli import COMMAND, MODULE, main

ROOT = Path(__file__).resolve().parent.parent
QUICKSTART = ["examples/quickstart/summary.md", "--source", "examples/quickstart/policy.md"]
PORTUGUESE = ["examples/portuguese/summary.md", "--source", "examples/portuguese/policy.html"]
# The line that opens the report of the quickstart.
QUICKSTART_FIRST_LINE = (
    "examples/quickstart/summary.md: 6 quoted passages "
    "(ok 3, bracketed 0, stitched 0, fail 2, short 1, artifact 0)"
)


@pytest.fixture(autouse=True)
def from_the_repository_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def run_json(capsys, arguments):
    status = main([*arguments, "--json"])
    return status, json.loads(capsys.readouterr().out)


def test_quickstart_report(capsys):
    assert main(QUICKSTART) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        QUICKSTART_FIRST_LINE,
        '  FAIL      line 15: "claims above 5,000 euros also require approval from the finance director"',
        "            not found: claims above 5 000 euros also require approval from the finance director",
        "            closest:   claims above 2 000 euros also require approval from the finance director",
        "                       score 0.98 in examples/quickstart/policy.md",
        '  FAIL      line 19: "Business class is allowed on any flight when the traveler is a director."',
        "            not found: business class is allowed on any flight when the traveler is a director",
        "            closest:   none (no run of three words from it appears in the sources)",
    ]


def test_a_failure_blocks_only_in_strict_mode(capsys):
    assert main(QUICKSTART) == 0
    assert main([*QUICKSTART, "--strict"]) == 1


def test_strict_mode_passes_a_document_with_nothing_wrong(tmp_path, capsys):
    document = tmp_path / "note.md"
    document.write_text('It says "Nobody may approve their own claim." and "ok".\n', encoding="utf-8")
    assert main([str(document), "--source", "examples/quickstart/policy.md", "--strict"]) == 0


def test_quickstart_json_carries_every_quotation(capsys):
    status, report = run_json(capsys, QUICKSTART)
    assert status == 0
    assert report["min_length"] == 30
    assert report["sources"] == ["examples/quickstart/policy.md"]
    [document] = report["documents"]
    assert document["counts"] == {
        "quotes": 6, "ok": 3, "bracketed": 0, "stitched": 0, "fail": 2, "short": 1, "artifact": 0,
    }
    assert [quote["status"] for quote in document["quotes"]] == ["ok", "ok", "ok", "fail", "fail", "short"]
    assert not any("set_aside" in quote for quote in document["quotes"])
    altered, invented = document["quotes"][3], document["quotes"][4]
    assert altered["closest"] == {
        "source": "examples/quickstart/policy.md",
        "text": "claims above 2 000 euros also require approval from the finance director",
        "score": 0.98,
        "inside_word": False,
    }
    assert invented["closest"] is None


def test_portuguese_example_matches_across_accents_and_html(capsys):
    status, report = run_json(capsys, PORTUGUESE)
    [document] = report["documents"]
    assert [quote["status"] for quote in document["quotes"]] == ["ok", "ok", "fail"]
    assert document["quotes"][2]["closest"] == {
        "source": "examples/portuguese/policy.html",
        "text": "a aprovacao cabe ao gestor do centro de custo que recebera o lancamento",
        "score": 0.96,
        "inside_word": False,
    }


def test_summary_prints_one_line_per_document_and_a_total(capsys):
    assert main(["examples/quickstart/summary.md", "examples/quickstart/summary.md", *QUICKSTART[1:], "--summary"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        QUICKSTART_FIRST_LINE,
        QUICKSTART_FIRST_LINE,
        "TOTAL 2 documents: 12 quoted passages (ok 6, bracketed 0, stitched 0, fail 4, short 2, artifact 0)",
    ]


def test_stitched_and_artifact_lines_are_listed(tmp_path, capsys):
    document = tmp_path / "note.md"
    document.write_text(
        'Out of order: "Nobody may approve their own claim ... Every claim needs an itemized receipt".\n'
        'Left open: "Approved claims are reimbursed in the next payroll run\n',
        encoding="utf-8",
    )
    assert main([str(document), "--source", "examples/quickstart/policy.md", "--strict"]) == 0
    out = capsys.readouterr().out
    assert "(ok 0, bracketed 0, stitched 1, fail 0, short 0, artifact 1)" in out
    assert "fragments found in examples/quickstart/policy.md, but not in the order quoted" in out
    assert "  ARTIFACT  line 2: unpaired quotation mark:" in out


def test_a_quotation_that_runs_over_a_line_break_is_reported_where_it_opens(tmp_path, capsys):
    document = tmp_path / "note.md"
    document.write_text(
        'Payment is quick: "Approved claims are reimbursed in the next\n'
        'payroll run after approval". Late claims are another matter: "Claims\n'
        'submitted after that period are paid in cash at the front desk".\n',
        encoding="utf-8",
    )

    # The second quotation is invented. Read line by line, the two of them
    # would be marks that did not pair, and nothing would stop a strict run.
    assert main([str(document), "--source", "examples/quickstart/policy.md", "--strict"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith("2 quoted passages (ok 1, bracketed 0, stitched 0, fail 1, short 0, artifact 0)")
    assert lines[1] == '  FAIL      line 2: "Claims submitted after that period are paid in cash at the front desk"'


def test_a_quotation_that_passes_without_its_bracketed_words_is_counted_and_listed(tmp_path, capsys):
    document = tmp_path / "note.md"
    document.write_text(
        'Hotels are capped: "the nightly [hotel] rate must not exceed 180 euros, taxes included".\n'
        'Late claims: "Claims [of employees] submitted after that period are paid only with written '
        'approval [of the director]".\n',
        encoding="utf-8",
    )
    arguments = [str(document), "--source", "examples/quickstart/policy.md"]

    # It passes: the words outside the brackets are in the source, in one piece.
    assert main([*arguments, "--strict"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[:3] == [
        f"{document.as_posix()}: 2 quoted passages (ok 0, bracketed 2, stitched 0, fail 0, short 0, artifact 0)",
        '  BRACKETED line 1: "the nightly [hotel] rate must not exceed 180 euros, taxes included"',
        "            found without [hotel], which examples/quickstart/policy.md uses near the passage",
    ]
    # The quotation is shortened on its line; the words set aside are always shown in full.
    assert lines[3].startswith('  BRACKETED line 2: "Claims [of employees] submitted') and lines[3].endswith('..."')
    assert lines[4:] == [
        "            found without [of employees] and [of the director], which examples/quickstart/policy.md "
        "uses near the passage",
    ]

    assert main([*arguments, "--summary"]) == 0
    assert "bracketed 2" in capsys.readouterr().out

    status, report = run_json(capsys, arguments)
    [first, second] = report["documents"][0]["quotes"]
    assert first == {
        "line": 1,
        "text": "the nightly [hotel] rate must not exceed 180 euros, taxes included",
        "status": "bracketed",
        "fragments_checked": 1,
        "found_in": ["examples/quickstart/policy.md"],
        "set_aside": ["hotel"],
    }
    assert (second["status"], second["set_aside"]) == ("bracketed", ["of employees", "of the director"])
    assert report["documents"][0]["counts"]["bracketed"] == 2


def test_a_stitched_failure_says_how_many_fragments_are_missing(tmp_path, capsys):
    document = tmp_path / "note.md"
    document.write_text(
        'It says "Nobody may approve their own claim ... unless the director signs it twice a year".\n',
        encoding="utf-8",
    )
    assert main([str(document), "--source", "examples/quickstart/policy.md"]) == 0
    out = capsys.readouterr().out
    assert "[1 of 2 fragments missing]" in out
    assert "not found: unless the director signs it twice a year" in out


def test_a_quotation_that_cuts_a_word_is_shown_next_to_the_whole_word(tmp_path, capsys):
    (tmp_path / "rules.md").write_text(
        "Unapproved claims are returned to the employee within five days.\n", encoding="utf-8"
    )
    (tmp_path / "note.md").write_text(
        'The note says "approved claims are returned to the employee".\n', encoding="utf-8"
    )
    arguments = [str(tmp_path / "note.md"), "--source", str(tmp_path / "rules.md")]

    assert main([*arguments, "--strict"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[2] == "            not found: approved claims are returned to the employee"
    assert lines[3] == "            closest:   unapproved claims are returned to the employee"
    assert lines[4].endswith("(the quotation begins or ends inside a word or a number)")

    status, report = run_json(capsys, arguments)
    assert report["documents"][0]["quotes"][0]["closest"]["inside_word"] is True


def test_the_minimum_length_is_an_option(capsys):
    status, report = run_json(capsys, [*QUICKSTART, "--min-length", "9"])
    assert report["min_length"] == 9
    assert report["documents"][0]["counts"] == {
        "quotes": 6, "ok": 4, "bracketed": 0, "stitched": 0, "fail": 2, "short": 0, "artifact": 0,
    }


def test_the_lowest_minimum_length_is_one(capsys):
    status, report = run_json(capsys, [*QUICKSTART, "--min-length", "1"])
    assert status == 0
    assert report["min_length"] == 1
    assert report["documents"][0]["counts"]["short"] == 0


def test_a_minimum_length_that_is_not_a_whole_number_is_a_usage_error(capsys):
    for value in ("abc", "0", "2.5"):
        with pytest.raises(SystemExit) as stopped:
            main([*QUICKSTART, "--min-length", value])
        assert stopped.value.code == 2
        assert "argument --min-length: must be a whole number, 1 or more" in capsys.readouterr().err


def test_a_run_with_no_source_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(["examples/quickstart/summary.md"])
    assert stopped.value.code == 2
    assert "the following arguments are required: --source" in capsys.readouterr().err


def test_a_missing_source_stops_the_run_with_exit_code_2(capsys):
    assert main(["examples/quickstart/summary.md", "--source", "examples/absent.md"]) == 2
    assert "examples/absent.md: no such file or folder" in capsys.readouterr().err


def test_a_missing_document_stops_the_run_in_the_same_words(capsys):
    # A document is a file, never a folder: apart from that, the message is
    # the one a missing source gets, and not the wording of the operating system.
    assert main(["examples/absent.md", "--source", "examples/quickstart/policy.md"]) == 2
    assert capsys.readouterr().err.splitlines() == [f"{COMMAND}: error: examples/absent.md: no such file"]


def notes_and_a_policy(tmp_path, monkeypatch):
    """Make a folder of notes to check, go to the folder above it, and return a source for them."""
    notes = tmp_path / "notes"
    (notes / "older").mkdir(parents=True)
    for name in ("b.md", "a.md", "c.txt", ".draft.md", "older/d.md"):
        (notes / name).write_text('It says "Nobody may approve their own claim." and no more.\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return str(ROOT / "examples" / "quickstart" / "policy.md")


def test_a_pattern_stands_for_the_files_it_matches(tmp_path, capsys, monkeypatch):
    # The shells of Windows hand "*.md" to the tool as it was typed, so the
    # tool expands it: here it is given unexpanded on every system.
    policy = notes_and_a_policy(tmp_path, monkeypatch)

    def documents_of(pattern):
        assert main([pattern, "--source", policy, "--summary"]) == 0
        return [line.split(":")[0] for line in capsys.readouterr().out.splitlines()]

    # Sorted by path, whatever order the system lists the folder in.
    assert documents_of("notes/*.md") == ["notes/a.md", "notes/b.md", "TOTAL 2 documents"]
    assert documents_of("notes/?.*") == ["notes/a.md", "notes/b.md", "notes/c.txt", "TOTAL 3 documents"]
    assert documents_of("notes/[bc].*") == ["notes/b.md", "notes/c.txt", "TOTAL 2 documents"]
    assert documents_of("notes/**/*.md") == ["notes/a.md", "notes/b.md", "notes/older/d.md", "TOTAL 3 documents"]
    # A name that starts with a dot is matched only by a pattern that writes the dot.
    assert documents_of("notes/.*.md") == ["notes/.draft.md"]


def test_what_a_pattern_matches_is_read_as_if_it_had_been_typed(tmp_path, capsys, monkeypatch):
    policy = notes_and_a_policy(tmp_path, monkeypatch)

    # A folder among the matches is not skipped quietly: a document is a file,
    # and the run stops as it does where a shell expanded the pattern.
    assert main(["notes/*", "--source", policy]) == 2
    assert capsys.readouterr().err.splitlines() == [f"{COMMAND}: error: notes/older: is a folder, not a file"]

    # Among the sources a folder is read as a folder: every supported file under it.
    status, report = run_json(capsys, ["notes/a.md", "--source", "no*"])
    assert status == 0
    assert report["sources"] == ["notes/a.md", "notes/b.md", "notes/c.txt", "notes/older/d.md"]


def test_a_pattern_that_matches_nothing_stops_the_run_with_one_line(tmp_path, capsys, monkeypatch):
    policy = notes_and_a_policy(tmp_path, monkeypatch)

    assert main(["notes/*.rst", "--source", policy]) == 2
    assert capsys.readouterr().err.splitlines() == [f"{COMMAND}: error: notes/*.rst: no file matches this pattern"]
    assert main(["notes/a.md", "--source", "rules/*.md"]) == 2
    assert capsys.readouterr().err.splitlines() == [
        f"{COMMAND}: error: rules/*.md: no file or folder matches this pattern"
    ]


def test_a_page_the_html_reader_gives_up_on_stops_the_run_with_one_line(tmp_path, capsys, monkeypatch):
    page = tmp_path / "rules.html"
    page.write_text("<p>Loans last 21 days.</p>", encoding="utf-8")

    def give_up(self, data):
        raise AssertionError("unexpected '[' char in declaration")

    monkeypatch.setattr("citation_verifier.sources._TextExtractor.feed", give_up)

    # Not the traceback of the standard library: one line, and the code of a
    # file that cannot be read.
    assert main(["examples/quickstart/summary.md", "--source", str(page)]) == 2
    [line] = capsys.readouterr().err.splitlines()
    assert line.startswith(f"{COMMAND}: error: ")
    assert line.endswith(
        "rules.html: not HTML that this version of Python can read (unexpected '[' char in declaration)"
    )


def test_a_document_named_after_the_sources_is_an_error_not_a_silent_misreading(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(["--source", "examples/quickstart/policy.md", "examples/quickstart/summary.md"])
    assert stopped.value.code == 2
    assert "DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]" in capsys.readouterr().err


def test_each_way_to_start_the_tool_is_called_by_its_own_name(capsys):
    def flat(text):
        # Without the colours of a terminal, and whatever the width of the page.
        return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", text).split())

    with pytest.raises(SystemExit):
        main(["--help"])
    as_a_command = flat(capsys.readouterr().out)
    started = subprocess.run(
        [sys.executable, "-m", "citation_verifier", "--help"], cwd=ROOT, capture_output=True, check=True
    )
    as_a_module = flat(started.stdout.decode("utf-8"))

    assert (COMMAND, MODULE) == ("citation-verifier", "python -m citation_verifier")
    assert as_a_command.startswith(f"usage: {COMMAND} DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]")
    assert f"example: {COMMAND} report.md --source policy.md pages/" in as_a_command
    assert as_a_module.startswith(f"usage: {MODULE} DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]")
    # Apart from the name, the two say the same.
    assert as_a_module.replace(MODULE, COMMAND) == as_a_command

    assert main(["examples/quickstart/summary.md", "--source", "examples/absent.md"]) == 2
    assert capsys.readouterr().err.startswith(f"{COMMAND}: error: ")


def test_a_document_is_never_its_own_source(tmp_path, capsys):
    (tmp_path / "memo.md").write_text(
        'The memo claims "this sentence exists only in the memo and nowhere else at all".\n',
        encoding="utf-8",
    )
    (tmp_path / "rules.md").write_text("Loans last twenty-one days for every member.\n", encoding="utf-8")

    status, report = run_json(capsys, [str(tmp_path / "memo.md"), "--source", str(tmp_path)])

    assert [quote["status"] for quote in report["documents"][0]["quotes"]] == ["fail"]


def test_another_document_in_a_folder_of_sources_is_read_as_a_source(tmp_path, capsys):
    # A known limit. Every supported file of a folder given as a source is
    # evidence, and that includes another text checked in the same run: two
    # summaries that carry the same invented sentence pass each other.
    (tmp_path / "policy.md").write_text(
        "Every travel claim is approved by the manager of the cost center.\n", encoding="utf-8"
    )
    summaries = [tmp_path / "summary-a.md", tmp_path / "summary-b.md"]
    for summary in summaries:
        summary.write_text(
            'The policy says "Managers may sign off their own travel claims when the total is below 400 euros."\n',
            encoding="utf-8",
        )
    documents = [str(summary) for summary in summaries]

    def checked_against(source):
        status, report = run_json(capsys, [*documents, "--source", str(source), "--strict"])
        quotes = [document["quotes"][0] for document in report["documents"]]
        evidence = [[Path(name).name for name in quote.get("found_in", [])] for quote in quotes]
        return status, [quote["status"] for quote in quotes], evidence

    assert checked_against(tmp_path / "policy.md") == (1, ["fail", "fail"], [[], []])
    # With the folder as the source, each summary is found in the other one.
    assert checked_against(tmp_path) == (0, ["ok", "ok"], [["summary-b.md"], ["summary-a.md"]])


def test_a_document_with_no_source_but_itself_stops_the_run(tmp_path, capsys):
    memo = tmp_path / "memo.md"
    memo.write_text('It says "something long enough to be checked against a source".\n', encoding="utf-8")
    assert main([str(memo), "--source", str(tmp_path)]) == 2
    assert "no source left to check it against" in capsys.readouterr().err


def test_the_report_is_utf8_where_the_system_would_write_something_else():
    # ASCII stands for an encoding that cannot write the text: on Windows, a
    # report sent to a file or to another program takes the code page of the
    # system, which has no room for most alphabets.
    environment = dict(os.environ, PYTHONIOENCODING="ascii")
    for form in ([], ["--json"]):
        done = subprocess.run(
            [sys.executable, "-m", "citation_verifier", *PORTUGUESE, *form],
            cwd=ROOT,
            env=environment,
            capture_output=True,
        )
        assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
        # The quotation as the document writes it, accents and all.
        assert "a aprovação cabe ao diretor do centro de custo" in done.stdout.decode("utf-8")


def test_output_is_identical_under_different_hash_seeds(tmp_path):
    # Two passages equally close to the quotation: the choice between them
    # must not depend on anything that changes from one process to the next.
    (tmp_path / "rules.md").write_text(
        "Members may borrow up to six items at a time when the desk is open.\n"
        "Guests may borrow up to six items at a time when a member signs.\n",
        encoding="utf-8",
    )
    (tmp_path / "note.md").write_text(
        'The note says "visitors may borrow up to seven items at a time".\n', encoding="utf-8"
    )
    tie = [str(tmp_path / "note.md"), "--source", str(tmp_path / "rules.md")]

    for arguments in (QUICKSTART, PORTUGUESE, tie):
        outputs = set()
        for seed in ("1", "2", "3"):
            done = subprocess.run(
                [sys.executable, "-m", "citation_verifier", *arguments, "--json"],
                cwd=ROOT,
                env=dict(os.environ, PYTHONHASHSEED=seed),
                capture_output=True,
                check=True,
            )
            outputs.add(done.stdout)
        assert len(outputs) == 1
        assert b'"fail"' in outputs.pop()
