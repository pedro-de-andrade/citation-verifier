"""The measurement command: how a quotation of the key gets its outcome, and what is counted."""

import csv
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from citation_verifier.cli import main as tool
from evaluation.measure import Judged, Rates, SetError, main, measure

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "evaluation"

RULES = (
    "Loans last twenty-one days for every member of the library.\n"
    "A member may renew a loan twice, unless another member has reserved the book.\n"
    "Late returns cost ten cents a day, up to the price of the book.\n"
)
LOANS = "Loans last twenty-one days for every member of the library."
RENEWALS = "A member may renew a loan twice, unless another member has reserved the book."
INVENTED = "Loans last ninety-one days for every member of the library."


def make_set(folder, document, rows, columns=None):
    """Write a one-case set: ``rows`` are (line, quotation, verdict) in document order."""
    case = folder / "cases" / "library"
    (case / "sources").mkdir(parents=True)
    (case / "sources" / "rules.md").write_text(RULES, encoding="utf-8")
    (case / "note.md").write_text(document, encoding="utf-8")
    columns = columns or ["id", "part", "document", "line", "quotation", "verdict", "kind", "probe"]
    with (folder / "answer_key.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, columns, extrasaction="ignore")
        writer.writeheader()
        for number, (line, quotation, verdict) in enumerate(rows, start=1):
            writer.writerow({
                "id": f"q{number}", "part": "tuning", "document": "library/note.md", "line": line,
                "quotation": quotation, "verdict": verdict, "kind": "", "probe": "",
            })
    return folder


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def outcomes(folder):
    return [item.outcome for item in measure(folder).judged]


def test_a_quotation_read_from_mark_to_mark_takes_the_status_the_tool_gave(tmp_path):
    document = (
        f'It says "{LOANS}" in the rules.\n'
        f'It also says "{INVENTED}" somewhere.\n'
        'The term "late returns" comes up, and so does “a loan”.\n'
    )
    rows = [(1, LOANS, "faithful"), (2, INVENTED, "altered"), (3, "late returns", "faithful"),
            (3, "a loan", "not-a-citation")]
    measurement = measure(make_set(tmp_path, document, rows))

    assert [item.outcome for item in measurement.judged] == ["ok", "fail", "short", "short"]
    # A short quotation was not judged: it agrees with the key only where the
    # key expects no verdict at all.
    assert [item.as_the_key for item in measurement.judged] == [True, True, False, True]
    assert measurement.outside == ()
    assert measurement.tally == {
        "ok": 1, "bracketed": 0, "stitched": 0, "fail": 1, "short": 2, "artifact": 0,
    }


def test_a_quotation_that_runs_over_a_line_break_takes_the_status_the_tool_gave(tmp_path):
    document = (
        'It says "Loans last twenty-one days for every\nmember of the library." in the rules.\n'
        '\n'
        'It also says "Loans last ninety-one days for every\nmember of the library." somewhere.\n'
    )
    folder = make_set(tmp_path, document, [(1, LOANS, "faithful"), (4, INVENTED, "altered")])

    assert outcomes(folder) == ["ok", "fail"]
    assert measure(folder).tally["artifact"] == 0


def test_a_quotation_left_open_over_a_line_break_counts_as_an_artifact(tmp_path):
    # It opens with a straight mark and closes, on the next line, with a curly one.
    document = (
        'It says "Loans last twenty-one days for every\n'
        "member of the library.\N{RIGHT DOUBLE QUOTATION MARK} in the rules.\n"
    )
    folder = make_set(tmp_path, document, [(1, LOANS, "faithful")])

    assert outcomes(folder) == ["artifact"]
    assert measure(folder).tally["artifact"] == 1


def test_marks_the_tool_does_not_read_leave_a_quotation_unseen(tmp_path):
    document = (
        f"It says '{LOANS}' in the rules.\n"
        f"And \N{LEFT-POINTING DOUBLE ANGLE QUOTATION MARK}{RENEWALS}"
        "\N{RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK} too.\n"
        "\n"
        "> Late returns cost ten cents a day,\n"
        "> up to the price of the book.\n"
    )
    rows = [(1, LOANS, "faithful"), (2, RENEWALS, "faithful"),
            (4, "Late returns cost ten cents a day, up to the price of the book.", "faithful")]

    assert outcomes(make_set(tmp_path, document, rows)) == ["unseen", "unseen", "unseen"]


def test_a_piece_that_fails_makes_the_whole_quotation_fail(tmp_path):
    # The inch mark closes the quotation early: the tool judges the first
    # piece, and the reader of its report sees a fail for this quotation.
    quotation = 'Loans last ninety-one days for every member who owns a 27" screen at home.'
    folder = make_set(tmp_path, f'It says "{quotation}" somewhere.\n', [(1, quotation, "fabricated")])

    assert outcomes(folder) == ["fail"]
    assert measure(folder).outside == ()


def test_a_piece_that_passes_does_not_stand_for_the_whole_quotation(tmp_path):
    quotation = 'Loans last twenty-one days for every member of the library "by rule" and nothing else.'
    folder = make_set(tmp_path, f'It says "{quotation}" somewhere.\n', [(1, quotation, "altered")])

    # Two pairs of marks, no artifact: the tool read two pieces and neither failed.
    assert outcomes(folder) == ["unseen"]
    assert measure(folder).tally == {
        "ok": 1, "bracketed": 0, "stitched": 0, "fail": 0, "short": 1, "artifact": 0,
    }


def test_a_quotation_is_never_taken_for_a_piece_of_its_neighbour(tmp_path):
    # The first quotation holds the words of the second and stands in marks
    # the tool skips. The result for the second one must not be spent on it.
    longer = f"{LOANS} And nothing else."
    document = f"First '{longer}' and then \"{LOANS}\" again.\n"
    folder = make_set(tmp_path, document, [(1, longer, "altered"), (1, LOANS, "faithful")])

    assert outcomes(folder) == ["unseen", "ok"]


def test_a_judged_result_that_is_not_in_the_key_is_reported(tmp_path, capsys):
    document = f'It says "{LOANS}" and also "{INVENTED}" somewhere.\n'
    folder = make_set(tmp_path, document, [(1, LOANS, "faithful")])

    [(name, result)] = measure(folder).outside
    assert (name, result.line, result.status) == ("library/note.md", 1, "fail")
    assert main(["--set", str(folder), "--details"]) == 0
    out = capsys.readouterr().out
    assert "  fail on text that is no quotation of the key: 1" in out
    assert "  cases/library/note.md line 1: fail" in out


def test_the_rates_are_counted_on_the_bases_least_favourable_to_the_tool(tmp_path, capsys):
    document = (
        f'One "{LOANS}" two "{RENEWALS}"\n'
        f'A faithful label on a text that is not there: "{INVENTED}"\n'
        f'An altered label on a text that is there: "{LOANS}"\n'
        'Altered and caught: "Loans last eleven days for every member of the library."\n'
        'Altered and too short to check: "eleven days"\n'
        "Fabricated, in marks the tool skips: 'Members under twelve borrow nothing at all, ever.'\n"
    )
    rows = [
        (1, LOANS, "faithful"), (1, RENEWALS, "faithful"), (2, INVENTED, "faithful"),
        (3, LOANS, "altered"), (4, "Loans last eleven days for every member of the library.", "altered"),
        (5, "eleven days", "altered"),
        (6, "Members under twelve borrow nothing at all, ever.", "fabricated"),
    ]
    folder = make_set(tmp_path, document, rows)

    assert outcomes(folder) == ["ok", "ok", "fail", "ok", "fail", "short", "unseen"]
    assert Rates.of(measure(folder).judged) == Rates(
        total=7, as_the_key=3,
        wrong=4, wrong_judged=2, wrong_fail=1,
        faithful=3, faithful_judged=3, faithful_alarm=1, faithful_bracketed=0,
        short=1, artifact=0, unseen=1,
    )
    assert main(["--set", str(folder)]) == 0
    out = capsys.readouterr().out
    assert "    1 of 4 (25.0%) of all wrong quotations" in out
    assert "    1 of 2 (50.0%) of the wrong quotations the tool judged" in out
    assert "    1 of 3 (33.3%) of the faithful quotations the tool judged" in out
    assert "    2 of 7 (28.6%) of all quotations: short 1, artifact 0, unseen 1" in out
    assert "  3 of 7 (42.9%)" in out


def test_no_false_alarm_is_stated_as_a_limit_not_as_never(tmp_path, capsys):
    folder = make_set(tmp_path, f'It says "{LOANS}" in the rules.\n', [(1, LOANS, "faithful")])

    assert main(["--set", str(folder)]) == 0
    assert '    none in 1 supports "below 300.0%" (3 in 1), not "never"' in capsys.readouterr().out


def test_a_stitched_or_misattributed_quotation_is_counted_apart(tmp_path):
    out_of_order = f"{RENEWALS} ... {LOANS}"
    document = f'It says "{out_of_order}" and, in the bylaws, "{LOANS}"\n'
    folder = make_set(tmp_path, document, [(1, out_of_order, "stitched"), (1, LOANS, "misattributed")])

    judged = measure(folder).judged
    assert [item.outcome for item in judged] == ["stitched", "ok"]
    # The tool cannot know which source the document names.
    assert [item.as_the_key for item in judged] == [True, False]
    assert Rates.of(judged).wrong == 0


def test_a_bracketed_quotation_passes_and_is_counted_apart(tmp_path, capsys):
    clarified = "A member may renew a loan [of a book] twice, unless another member has reserved the book."
    turned = "Loans last twenty-one days for every [late] member of the library."
    document = f'One "{clarified}" two "{turned}" three "{LOANS}"\n'
    rows = [(1, clarified, "faithful"), (1, turned, "altered"), (1, LOANS, "faithful")]
    folder = make_set(tmp_path, document, rows)

    judged = measure(folder).judged
    assert [item.outcome for item in judged] == ["bracketed", "bracketed", "ok"]
    # It passes: what the key expects of a faithful quotation, and a miss on an altered one.
    assert [item.as_the_key for item in judged] == [True, False, True]
    rates = Rates.of(judged)
    assert (rates.faithful_judged, rates.faithful_alarm, rates.faithful_bracketed) == (2, 0, 1)
    assert (rates.wrong_judged, rates.wrong_fail) == (1, 0)

    assert main(["--set", str(folder)]) == 0
    out = capsys.readouterr().out
    assert (
        "  bracketed: faithful quotations that pass once their bracketed words are set aside\n"
        "    1 of 2 (50.0%) of the faithful quotations the tool judged\n"
    ) in out
    assert "  ok 1, bracketed 2, stitched 0, fail 0, short 0, artifact 0" in out


@pytest.mark.parametrize(
    "document, rows, message",
    [
        (f'It says "{LOANS}"\n', [(2, LOANS, "faithful")], "q1: quotation not found at line 2"),
        (f'It says "{LOANS}"\n', [(1, "Loans last forever.", "faithful")], "q1: quotation not found at line 1"),
        (f"It says {LOANS}\n", [(1, LOANS, "faithful")], "q1: quotation not found at line 1"),
        (f'"{LOANS}" and "{LOANS}"\n', [(1, LOANS, "faithful")], "q1: quotation found more than once at line 1"),
        (f'It says "{LOANS}"\n', [(1, LOANS, "true")], "q1: unknown verdict 'true'"),
        (f'It says "{LOANS}"\n', [(0, LOANS, "faithful")], "q1: the line must be a whole number, 1 or more"),
    ],
)
def test_a_key_that_does_not_fit_its_documents_stops_the_run(tmp_path, capsys, document, rows, message):
    assert main(["--set", str(make_set(tmp_path, document, rows))]) == 2
    assert message in capsys.readouterr().err


def test_a_key_with_a_missing_column_a_repeated_id_or_an_absent_document_stops_the_run(tmp_path):
    folder = make_set(tmp_path / "a", f'It says "{LOANS}"\n', [(1, LOANS, "faithful")], columns=["id", "line"])
    with pytest.raises(SetError, match="column missing: part, document, quotation, verdict, kind, probe"):
        measure(folder)

    folder = make_set(tmp_path / "b", f'It says "{LOANS}"\n', [(1, LOANS, "faithful")])
    key = folder / "answer_key.csv"
    key.write_text(key.read_text(encoding="utf-8") * 2, encoding="utf-8")
    with pytest.raises(SetError, match="unknown verdict 'verdict'|the id q1 is used twice"):
        measure(folder)

    folder = make_set(tmp_path / "c", f'It says "{LOANS}"\n', [(1, LOANS, "faithful")])
    (folder / "cases" / "library" / "note.md").rename(folder / "cases" / "library" / "other.md")
    with pytest.raises(SetError, match="q1: no document cases/library/note.md"):
        measure(folder)


def test_the_second_labelling_is_compared_with_the_first_as_it_stood(tmp_path, capsys):
    document = f'One "{LOANS}" two "{RENEWALS}" three "{INVENTED}"\n'
    # The key as it is now: q1 changed at adjudication, q3 after the first run.
    rows = [(1, LOANS, "altered"), (1, RENEWALS, "faithful"), (1, INVENTED, "fabricated")]
    folder = make_set(tmp_path, document, rows)
    write_csv(folder / "second_review.csv", ["id", "verdict"],
              [["q1", "altered"], ["q2", "faithful"], ["q3", "altered"]])
    write_csv(folder / "adjudication.csv", ["id", "first", "second", "decided", "reason"],
              [["q1", "faithful", "altered", "altered", "a word differs"]])
    write_csv(folder / "label_changes.csv", ["id", "when", "was", "now", "reason"],
              [["q3", "first-run", "altered", "fabricated", "nothing of it is in the source"]])

    measurement = measure(folder)
    assert (measurement.second.same, measurement.second.total) == (2, 3)
    assert measurement.second.decisions == (("faithful", "altered", "altered", 1),)
    assert measurement.changes == (("first-run", 1),)
    assert main(["--set", str(folder)]) == 0
    out = capsys.readouterr().out
    assert "  same verdict as the first labelling: 2 of 3 (66.7%)" in out
    assert "    faithful / altered -> altered  1" in out
    assert "LABELS CHANGED AFTER ADJUDICATION\n  first-run 1" in out


def test_a_disagreement_without_a_recorded_decision_stops_the_run(tmp_path):
    folder = make_set(tmp_path, f'It says "{LOANS}"\n', [(1, LOANS, "faithful")])
    write_csv(folder / "second_review.csv", ["id", "verdict"], [["q1", "altered"]])

    with pytest.raises(SetError, match="q1: the two labellings differ and no decision is recorded"):
        measure(folder)

    write_csv(folder / "adjudication.csv", ["id", "first", "second", "decided"],
              [["q1", "faithful", "altered", "altered"]])
    with pytest.raises(SetError, match="q1: the decision is not the label in answer_key.csv"):
        measure(folder)


def test_save_writes_what_was_printed_with_one_line_ending(tmp_path, capsys):
    folder = make_set(tmp_path, f'It says "{LOANS}"\n', [(1, LOANS, "faithful")])

    assert main(["--set", str(folder), "--save", "--details"]) == 0
    printed = capsys.readouterr().out
    saved = (folder / "report.txt").read_bytes()
    assert b"\r" not in saved
    # The saved report leaves the details out.
    assert printed.startswith(saved.decode("utf-8").rstrip("\n"))
    assert "EVERY QUOTATION" in printed and b"EVERY QUOTATION" not in saved


def test_the_shipped_set_gives_the_pinned_report(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == (SHIPPED / "report.txt").read_text(encoding="utf-8")


def test_the_shipped_key_covers_everything_the_tool_judged():
    measurement = measure(SHIPPED)
    with (SHIPPED / "answer_key.csv").open(encoding="utf-8", newline="") as handle:
        assert len(measurement.judged) == sum(1 for _ in csv.DictReader(handle))
    assert measurement.outside == ()


def disputed_and_counted_for_the_tool(folder):
    """The quotations the two labellings disputed that the key still counts as judged right.

    Such a quotation may count for the tool only when it would under both
    verdicts: a disputed label is read against the tool.
    """
    with (folder / "adjudication.csv").open(encoding="utf-8", newline="") as handle:
        disputed = {record["id"]: (record["first"], record["second"]) for record in csv.DictReader(handle)}
    found = []
    for item in measure(folder).judged:
        if item.row.id in disputed and item.as_the_key:
            under_each = [
                Judged(replace(item.row, verdict=verdict), item.outcome).as_the_key
                for verdict in disputed[item.row.id]
            ]
            if not all(under_each):
                found.append(item.row.id)
    return disputed, found


def test_a_verdict_the_two_labellings_dispute_never_counts_for_the_tool():
    disputed, counted_for_the_tool = disputed_and_counted_for_the_tool(SHIPPED)
    assert len(disputed) == 3
    assert counted_for_the_tool == []


def test_a_disputed_verdict_kept_in_favour_of_the_tool_is_found(tmp_path):
    # The tool passes this quotation. One labelling calls it faithful, the
    # other altered, and the key keeps the verdict under which the tool is right.
    folder = make_set(tmp_path, f'It says "{LOANS}"\n', [(1, LOANS, "faithful")])
    write_csv(folder / "second_review.csv", ["id", "verdict"], [["q1", "altered"]])
    write_csv(folder / "adjudication.csv", ["id", "first", "second", "decided", "reason"],
              [["q1", "faithful", "altered", "faithful", "nothing is left out"]])

    assert disputed_and_counted_for_the_tool(folder) == ({"q1": ("faithful", "altered")}, ["q1"])


def test_the_tool_counts_the_same_when_it_is_run_from_its_command_line(capsys, monkeypatch):
    monkeypatch.chdir(SHIPPED)
    total = dict.fromkeys(("ok", "bracketed", "stitched", "fail", "short", "artifact"), 0)
    for case in sorted(path for path in Path("cases").iterdir() if path.is_dir()):
        documents = sorted(path.as_posix() for path in case.iterdir() if path.is_file())
        assert tool([*documents, "--source", (case / "sources").as_posix(), "--json"]) == 0
        for document in json.loads(capsys.readouterr().out)["documents"]:
            for status in total:
                total[status] += document["counts"][status]

    assert measure(SHIPPED).tally == total


def test_the_report_is_identical_under_different_hash_seeds_and_from_another_folder(tmp_path):
    outputs = set()
    for seed, folder in (("1", ROOT), ("2", ROOT), ("3", tmp_path)):
        done = subprocess.run(
            [sys.executable, "-m", "evaluation", "--details"],
            cwd=folder,
            env=dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=str(ROOT)),
            capture_output=True,
            check=True,
        )
        outputs.add(done.stdout)
    assert len(outputs) == 1
    assert b"EVERY QUOTATION" in outputs.pop()
