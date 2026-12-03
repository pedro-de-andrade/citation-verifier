"""The package: what pip reads to install the tool, and what an install puts in place.

The first tests read pyproject.toml and always run. The others need the tool
installed in the Python that runs them (``python -m pip install .``): they
start the installed command and compare it with the code of the repository.
Where the tool is not installed they are skipped; on a build server they fail
instead (see conftest.py).
"""

import importlib
import importlib.metadata
import json
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

import citation_verifier
from citation_verifier.cli import COMMAND, _parser, main

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "citation_verifier"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
QUICKSTART = ["examples/quickstart/summary.md", "--source", "examples/quickstart/policy.md"]

# What colours a help text on a terminal: left out before two texts are compared.
COLOUR = re.compile(r"\x1b\[[0-9;]*m")


def test_the_tests_run_the_code_of_the_repository():
    # The comparisons below are between an installed copy and this code.
    assert Path(citation_verifier.__file__).resolve().parent == TOOL


def test_the_package_installs_one_command_and_it_is_the_function_the_tests_call():
    assert PROJECT["scripts"] == {COMMAND: "citation_verifier.cli:main"}
    module, _, function = PROJECT["scripts"][COMMAND].partition(":")
    assert getattr(importlib.import_module(module), function) is main


def test_the_tool_asks_for_no_other_package():
    assert "dependencies" not in PROJECT
    assert "optional-dependencies" not in PROJECT


def test_the_version_is_written_in_one_place():
    # pyproject.toml leaves it to citation_verifier/__init__.py.
    assert "version" not in PROJECT
    assert PROJECT["dynamic"] == ["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", citation_verifier.__version__)


def test_the_package_is_described_in_the_words_of_the_help():
    promise = " ".join(_parser().description.split()).split(". ", 1)[0] + "."
    assert PROJECT["description"] == promise


def test_the_package_is_named_like_its_command_and_its_repository():
    assert PROJECT["name"] == COMMAND
    assert PROJECT["urls"]["Repository"].endswith("/" + COMMAND)


def test_on_a_build_server_a_test_that_cannot_run_fails(monkeypatch, cannot_run_here):
    monkeypatch.setenv("CI", "true")
    with pytest.raises(pytest.fail.Exception, match="no history. Fetch it"):
        cannot_run_here("no history", "Fetch it")

    for not_a_build_server in ("", "false"):
        monkeypatch.setenv("CI", not_a_build_server)
        with pytest.raises(pytest.skip.Exception, match="no history"):
            cannot_run_here("no history", "Fetch it")


@pytest.fixture
def installed(cannot_run_here):
    """The tool as it is installed in the Python that runs the tests."""
    on_a_build_server = "The workflow has to install the package before it runs the tests"
    try:
        distribution = importlib.metadata.distribution(PROJECT["name"])
    except importlib.metadata.PackageNotFoundError:
        cannot_run_here("the tool is not installed in this Python (python -m pip install .)", on_a_build_server)
    where = json.loads(distribution.read_text("direct_url.json") or "{}")
    if where.get("dir_info", {}).get("editable"):
        cannot_run_here(
            "the tool is installed in editable mode, which points back at the repository: "
            "there is no copy to compare",
            on_a_build_server,
        )
    return distribution


def command_of(distribution):
    """Return the file that the install wrote for the command."""
    outside = [file for file in distribution.files if file.parts[0] == ".."]
    assert [Path(file.name).stem for file in outside] == [COMMAND], (
        "besides the package, the install is expected to write one file: the command"
    )
    return outside[0].locate()


def run(command, *arguments, cwd):
    done = subprocess.run([str(command), *arguments], cwd=cwd, capture_output=True)
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def test_the_installed_package_holds_the_tool_and_nothing_else(installed):
    inside = [file for file in installed.files if file.parts[0] != ".."]

    # Two folders: the tool, and what pip records about the install.
    assert {file.parts[0] for file in inside} == {
        "citation_verifier",
        f"citation_verifier-{installed.version}.dist-info",
    }
    # No evaluation/, tests/ or examples/, and no package the tool would need to run.
    assert not installed.requires

    # Every module of the repository is there, and it is the same text.
    copies = {
        file.name: file.locate()
        for file in inside
        if file.parent.name == "citation_verifier" and file.suffix == ".py"
    }
    ours = {path.name: path for path in TOOL.glob("*.py")}
    assert sorted(copies) == sorted(ours)
    for name, path in ours.items():
        installed_lines = copies[name].read_text(encoding="utf-8").splitlines()
        assert installed_lines == path.read_text(encoding="utf-8").splitlines(), (
            f"the installed {name} is not the one of the repository: install the tool again"
        )
    assert installed.version == citation_verifier.__version__


def test_the_installed_command_prints_what_the_code_of_the_repository_prints(
    installed, tmp_path, monkeypatch, capsys
):
    command = command_of(installed)
    # A folder with the example and without the code: there the command can
    # only run what was installed.
    shutil.copytree(ROOT / "examples" / "quickstart", tmp_path / "examples" / "quickstart")
    monkeypatch.chdir(tmp_path)

    for arguments, code in ((QUICKSTART, 0), ([*QUICKSTART, "--strict"], 1), ([*QUICKSTART, "--json"], 0)):
        returned, printed, _ = run(command, *arguments, cwd=tmp_path)

        assert main(arguments) == code
        assert returned == code
        ours = capsys.readouterr().out
        assert "examples/quickstart/summary.md" in ours
        assert printed.splitlines() == ours.splitlines()

    returned, _, complaint = run(command, "examples/quickstart/summary.md", "--source", "absent.md", cwd=tmp_path)
    assert returned == 2
    assert complaint.startswith(f"{COMMAND}: error: absent.md: no such file or folder")


def test_the_installed_command_calls_itself_by_its_name(installed, tmp_path):
    command = command_of(installed)

    _, help_text, _ = run(command, "--help", cwd=tmp_path)
    help_text = COLOUR.sub("", help_text)
    assert help_text.startswith(f"usage: {COMMAND} DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]")
    assert f"example: {COMMAND} report.md --source policy.md pages/" in help_text

    _, version, _ = run(command, "--version", cwd=tmp_path)
    assert version.strip() == f"{COMMAND} {citation_verifier.__version__}"
