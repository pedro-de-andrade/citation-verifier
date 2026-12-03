"""What the test files share."""

import os

import pytest


@pytest.fixture
def cannot_run_here():
    """Give a test the way to stop when this copy lacks what the test needs.

    Two tests need more than the files: one the whole history, the other the
    tool installed. On a reader's machine such a test is skipped, with its
    reason. On a build server, which sets CI, it fails: there the workflow is
    what fetches the history and installs the package, and a skipped test
    would hide the day it stops doing so.
    """

    def stop(reason, on_a_build_server):
        if os.environ.get("CI", "").lower() not in ("", "0", "false"):
            pytest.fail(f"{reason}. {on_a_build_server}")
        pytest.skip(reason)

    return stop
