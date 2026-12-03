"""Faithful quotations that used to fail, and the changes each rule must still catch.

Every case stands for a kind of false alarm that the labelled set of
``evaluation/`` counted. The first list holds a quotation that says what its
source says and has to pass. The second holds a quotation that looks the same
to a rule written too loosely, and has to fail. The text is written for this
file.
"""

import pytest

from citation_verifier import Source, check_document
from citation_verifier.sources import html_to_text
from citation_verifier.verify import FAIL, OK


def judge(name, source_text, quoted):
    text = html_to_text(source_text) if name.endswith(".html") else source_text
    [result] = check_document(f'The summary says "{quoted}" about it.', [Source.from_text(name, text)])
    return result


@pytest.mark.parametrize(
    ("name", "source_text", "quoted"),
    [
        pytest.param(
            "rules.md",
            "The member fills in the [renewal form](forms/renewal.md) before the loan ends.",
            "The member fills in the renewal form before the loan ends.",
            id="link-address",
        ),
        pytest.param(
            "rules.md",
            "A reserved item is held at the desk for five days[^1] from the day the member is told.\n\n"
            "[^1]: Days on which the library is closed are not counted.",
            "A reserved item is held at the desk for five days from the day the member is told.",
            id="footnote-mark",
        ),
        pytest.param(
            "rules.md",
            "A loan may be renewed twice, ~~or three times with a note from the desk,~~ unless the item is reserved.",
            "A loan may be renewed twice, unless the item is reserved.",
            id="struck-text",
        ),
        pytest.param(
            "rules.html",
            "<p>A member who loses an item pays the price listed in the catalogue<sup>1</sup> before "
            "borrowing again.</p><p><sup>1</sup> The price on the day of the loss.</p>",
            "A member who loses an item pays the price listed in the catalogue before borrowing again.",
            id="raised-note-number",
        ),
    ],
)
def test_a_faithful_quotation_passes(name, source_text, quoted):
    assert judge(name, source_text, quoted).status == OK


@pytest.mark.parametrize(
    ("name", "source_text", "quoted"),
    [
        pytest.param(
            "rules.md",
            "Late fees are waived under clause 4[b](ii) of the lending rules for members under sixteen.",
            "Late fees are waived under clause 4[b](iii) of the lending rules",
            id="brackets-that-are-not-a-link",
        ),
        pytest.param(
            "rules.md",
            "The fee is waived for a request that cites decision [12] of the library board.",
            "The fee is waived for a request that cites decision [13] of the library board.",
            id="number-in-brackets-without-a-caret",
        ),
        pytest.param(
            "rules.md",
            "A loan may be renewed twice, ~~or three times with a note from the desk,~~ unless the item is reserved.",
            "A loan may be renewed twice, or three times with a note from the desk",
            id="struck-text-quoted-as-current",
        ),
        pytest.param(
            "rules.html",
            "<p>Each reading room keeps a free area of 25 m<sup>2</sup> for every ten seats.</p>",
            "Each reading room keeps a free area of 25 m for every ten seats.",
            id="raised-number-that-is-an-exponent",
        ),
    ],
)
def test_a_changed_quotation_still_fails(name, source_text, quoted):
    assert judge(name, source_text, quoted).status == FAIL
