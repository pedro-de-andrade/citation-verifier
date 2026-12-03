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
        pytest.param(
            "rules.html",
            "<ul><li>Late returns pause the card until the item is back.</li><li>Renewals are free.</li></ul>",
            "- Late returns pause the card until the item is back.",
            id="list-marker-inside-the-marks",
        ),
        pytest.param(
            "rules.md",
            "Late returns pause the card until the item is back \N{EM DASH} and a second notice is sent.",
            "Late returns pause the card until the item is back\N{EM DASH}",
            id="dash-left-at-the-end",
        ),
        pytest.param(
            "rules.md",
            "A loan may be renewed twice at the desk or online. The third renewal needs a note from "
            "the desk. Late returns pause the card until the item is back.",
            "A loan may be renewed twice at the desk or online . . . Late returns pause the card until the "
            "item is back.",
            id="omission-marks-set-apart-by-spaces",
        ),
        pytest.param(
            "rules.md",
            "A loan is renewed at the desk, and when the item is reserved by another member it is not renewed.",
            "[W]hen the item is reserved by another member it is not renewed.",
            id="capital-letter-changed-in-brackets",
        ),
        pytest.param(
            "rules.md",
            "The library lent 12,480 items last year, and 3,150 of them were films.",
            "The library lent 12480 items last year, and 3150 of them were films.",
            id="thousands-written-without-a-mark",
        ),
        pytest.param(
            "rules.html",
            "<p>A lost item is charged at its replacement price, up to R$&nbsp;350,00 for each loan.</p>",
            "A lost item is charged at its replacement price, up to R$350,00 for each loan.",
            id="space-after-a-currency-sign",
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
        pytest.param(
            "rules.md",
            "The cold store for film reels is kept at 5 degrees or lower at all times.",
            "-5 degrees or lower at all times",
            id="dash-that-may-be-a-minus-sign",
        ),
        pytest.param(
            "rules.md",
            "The closing balance of the petty cash account was 1.200,00 in March.",
            "The closing balance of the petty cash account was 1.200,00-",
            id="dash-that-may-be-a-minus-sign-after-an-amount",
        ),
        pytest.param(
            "rules.md",
            "A loan may be renewed twice at the desk or online. Late returns pause the card until the "
            "item is back.",
            "A loan may be renewed three times at the desk or online . . . Late returns pause the card "
            "until the item is back.",
            id="word-changed-next-to-spaced-omission-marks",
        ),
        pytest.param(
            "rules.md",
            "A loan is renewed at the desk, and when the item is reserved by another member it is not renewed.",
            "[T]hen the item is reserved by another member it is not renewed.",
            id="letter-in-brackets-that-makes-another-word",
        ),
        pytest.param(
            "rules.md",
            "The library lent 12,480 items last year, and 3,150 of them were films.",
            "The library lent 1248 items last year, and 3150 of them were films.",
            id="digit-dropped-from-a-number",
        ),
        pytest.param(
            "rules.md",
            "Over the whole of last year the library lent 12480 items to its members.",
            "Over the whole of last year the library lent 12",
            id="number-cut-where-its-thousands-begin",
        ),
        pytest.param(
            "rules.html",
            "<p>A lost item is charged at its replacement price, up to R$&nbsp;350,00 for each loan.</p>",
            "A lost item is charged at its replacement price, up to R$35,00 for each loan.",
            id="amount-changed-after-a-currency-sign",
        ),
    ],
)
def test_a_changed_quotation_still_fails(name, source_text, quoted):
    assert judge(name, source_text, quoted).status == FAIL
