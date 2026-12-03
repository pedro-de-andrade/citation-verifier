"""The README, read as a test: what it shows is what the commands print.

A block of output in the README stands under the command that prints it. The
tests below run each of those commands and compare, so a count cannot change
without the README changing in the same commit. They also keep one wording
for the six statuses in the help text and in the two README files.
"""

import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from citation_verifier.cli import _parser
from citation_verifier.cli import main as tool
from citation_verifier.verify import MEANINGS, STATUSES
from evaluation.measure import main as evaluation

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
EVALUATION_README = ROOT / "evaluation" / "README.md"

# How a line of a block of commands starts. Any other block is output.
COMMAND = ("python -m ", "git ")
# The commands a block of output may stand under, and what runs each of them here.
RUN_HERE = {"python -m citation_verifier": tool, "python -m evaluation": evaluation}
# A file as it was at one commit. Run only where the history is there.
FROM_HISTORY = re.compile(r"git show [0-9a-f]{7,40}:[\w./-]+")

OMITTED = "..."
FENCE = re.compile(r"^```\w*\s*$")
# What must not be stated in the text unless a command prints it: a count
# ("4 of 94"), a percentage, a score ("0.98").
COUNT = re.compile(r"\b\d+ of \d+\b|\b\d+(?:\.\d+)?%|\b0\.\d\d\b")


@pytest.fixture(autouse=True)
def from_the_repository_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def read(path):
    return path.read_text(encoding="utf-8")


def flat(text):
    """Return a text on one line and without code marks, to compare wordings."""
    return " ".join(text.replace("`", "").split())


def blocks(text):
    """Split a Markdown text into its prose and its fenced blocks, in order."""
    found, current, fenced = [], [], False
    for line in text.splitlines():
        if FENCE.match(line):
            found.append(("fenced" if fenced else "prose", current))
            current, fenced = [], not fenced
        else:
            current.append(line.rstrip())
    assert not fenced, "a fenced block is left open"
    found.append(("prose", current))
    return found


def prose(text):
    return "\n".join(line for kind, lines in blocks(text) if kind == "prose" for line in lines)


def outputs(text):
    """Return (command, lines shown) for every block of output of a Markdown text.

    A fenced block is a command when each of its lines starts like one.
    Any other fenced block is output, and belongs to the command above it.
    """
    command, found = None, []
    for kind, lines in blocks(text):
        if kind == "prose":
            continue
        written = [line for line in lines if line.strip()]
        assert written, "a fenced block with nothing in it"
        if all(line.startswith(COMMAND) for line in written):
            command = written[-1]
        else:
            assert command is not None, f"a block of output with no command above it: {written[:1]}"
            found.append((command, lines))
    return found


def printed_by(command, capsys):
    """Return the lines a command prints, or None where it cannot be run."""
    if FROM_HISTORY.fullmatch(command):
        return _from_history(command)
    for prefix, run in RUN_HERE.items():
        if command.startswith(prefix):
            run(shlex.split(command[len(prefix):]))
            return capsys.readouterr().out.splitlines()
    raise AssertionError(f"the README shows output for a command no test can run: {command}")


def _from_history(command):
    """Return what a "git show" prints, or None in a copy that has no history.

    A shallow clone, which is what a build server usually makes, has only the
    latest commit. So does a copy of the files without their repository.
    """
    git = shutil.which("git")
    if git is None or not (ROOT / ".git").exists():
        return None
    shallow = subprocess.run(
        [git, "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True
    )
    if shallow.returncode != 0 or shallow.stdout.strip() != "false":
        return None
    done = subprocess.run([git, *shlex.split(command)[1:]], cwd=ROOT, capture_output=True)
    assert done.returncode == 0, f"`{command}` failed: the history no longer has that commit"
    return done.stdout.decode("utf-8").splitlines()


def is_shown_in(shown, printed):
    """True when the lines shown are lines printed: in order, and next to each other.

    A line of three dots stands for lines left out. Between two such lines,
    nothing may be skipped: a line cannot be dropped quietly.
    """
    runs, current = [], []
    for line in shown:
        if line.strip() == OMITTED:
            runs.append(current)
            current = []
        else:
            current.append(line)
    runs.append(current)

    position = 0
    for run in (run for run in runs if run):
        starts = range(position, len(printed) - len(run) + 1)
        position = next((at + len(run) for at in starts if printed[at:at + len(run)] == run), None)
        if position is None:
            return False
    return True


SHOWN = outputs(read(README))


def test_the_quickstart_and_the_measurement_are_shown_with_their_output():
    commands = [command for command, _ in SHOWN]
    assert "python -m citation_verifier examples/quickstart/summary.md --source examples/quickstart/policy.md" in commands
    assert "python -m evaluation" in commands
    assert any("RATES" in lines for command, lines in SHOWN if command == "python -m evaluation")


@pytest.mark.parametrize(
    "command, shown", SHOWN, ids=[f"block {number}" for number in range(1, len(SHOWN) + 1)]
)
def test_a_block_of_output_is_what_its_command_prints(command, shown, capsys):
    printed = printed_by(command, capsys)
    if printed is None:
        pytest.skip(f"no history in this copy of the repository: `{command}`")
    assert is_shown_in(shown, [line.rstrip() for line in printed]), (
        f"the README shows something that `{command}` does not print"
    )


def test_a_line_left_out_of_a_block_has_to_be_marked():
    printed = ["RATES", "  first", "  second", "  third"]

    assert is_shown_in(["RATES", "  first"], printed)
    assert is_shown_in(["  first", OMITTED, "  third"], printed)
    assert not is_shown_in(["  first", "  third"], printed)
    assert not is_shown_in(["  third", OMITTED, "  first"], printed)
    assert not is_shown_in(["  fourth"], printed)


def stands_in(count, printed):
    """True when a count is in a text as a count of its own, not inside a longer one."""
    return re.search(rf"(?<![\d.]){re.escape(count)}(?!\d)", printed) is not None


def test_every_count_in_the_text_stands_in_a_block_of_output():
    printed = "\n".join(line for _, lines in SHOWN for line in lines)
    # Read on one line, so that a count broken at the end of a line is still seen.
    stated = sorted(set(COUNT.findall(flat(prose(read(README))))))
    missing = [count for count in stated if not stands_in(count, printed)]

    assert stated, "the text of the README states no count at all: is the pattern still right?"
    assert not missing, f"stated in the text of the README and printed by no command shown: {missing}"


def test_a_count_is_not_found_inside_a_longer_one():
    printed = "    14 of 94 (14.9%) of the faithful quotations the tool judged"

    assert stands_in("14 of 94", printed)
    assert stands_in("14.9%", printed)
    assert not stands_in("4 of 94", printed)
    assert not stands_in("14 of 9", printed)
    assert not stands_in("4.9%", printed)


def test_the_evaluation_readme_leaves_the_counts_to_the_report():
    stated = COUNT.findall(read(EVALUATION_README))
    assert not stated, f"no test compares a count written in evaluation/README.md: {stated}"


def headings(text):
    """Return the headings of a Markdown text, each written the way a link names it."""
    return {
        re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        for heading in re.findall(r"^#+ (.+)$", prose(text), re.MULTILINE)
    }


@pytest.mark.parametrize("document", [README, EVALUATION_README], ids=["README.md", "evaluation/README.md"])
def test_every_link_and_every_entry_a_readme_names_exists(document):
    text = prose(read(document))
    name = document.relative_to(ROOT).as_posix()

    for target in re.findall(r"\]\((?!https?:)([^)]+)\)", text):
        path, _, anchor = target.partition("#")
        linked = document.parent / path if path else document
        assert linked.exists(), f"{name} links to a file that is not there: {target}"
        assert not anchor or anchor in headings(read(linked)), (
            f"{name} links to a heading that is not there: {target}"
        )

    decisions = read(ROOT / "DECISIONS.md")
    named = re.findall(r"\bentr(?:y|ies) (\d+)(?: (?:to|and) (\d+))?", text, re.IGNORECASE)
    assert named, f"{name} names no entry of the decision log: is the pattern still right?"
    for number in {number for pair in named for number in pair if number}:
        assert f"\n## {number}. " in decisions, f"{name} names entry {number}, which the log does not have"


def test_the_six_statuses_have_one_wording(capsys):
    with pytest.raises(SystemExit):
        tool(["--help"])
    help_text = flat(capsys.readouterr().out)
    readme, evaluation_readme = flat(read(README)), flat(read(EVALUATION_README))

    for status in STATUSES:
        meaning = MEANINGS[status]
        assert f" {status} {meaning} " in help_text + " "
        # In both files a row of a table: the status, then its meaning, and nothing else.
        assert f"| {status} | {meaning} |" in readme
        assert f"| {status} | {meaning} |" in evaluation_readme


def test_the_readme_describes_the_command_in_the_words_of_its_help():
    parser = _parser()
    readme = flat(read(README))

    promise, how = flat(parser.description).split(". ", 1)
    assert promise.startswith("Check that ")
    assert promise[len("Check that "):] in readme
    assert how in readme

    for action in parser._actions:
        if action.dest in ("help", "version"):
            continue
        assert flat(action.help) in readme, f"the README does not describe {action.dest} as the help does"
        for name in action.option_strings or [action.metavar]:
            assert name in readme


def test_the_evaluation_readme_names_every_option_of_its_command(capsys):
    with pytest.raises(SystemExit):
        evaluation(["--help"])
    options = set(re.findall(r"--[a-z]+(?:-[a-z]+)*", capsys.readouterr().out)) - {"--help"}

    assert options
    assert not [option for option in sorted(options) if option not in read(EVALUATION_README)]
