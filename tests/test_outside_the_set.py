"""What the labelled set does not cover.

The second labelling of the set of ``evaluation/`` came back with a list of
kinds of wrong quotation that the set has no example of. The first list holds
the ones the tool reports as ``fail`` all the same. The second holds what it
cannot see: the quoted words are in the source, and what is wrong lies outside
them. Those pass, and the README says so. Text struck out and quoted as
current is on that list too, and has its case in ``test_false_alarms.py``.

A review of the whole project, made before it was published, added a third
list: quotations that pass and should not, where what is wrong is a sign or a
mark next to a number. No rule covers them yet. They are kept here so that
the README can say what the tool does with them, and so that the day a rule
changes one of them a test says so.

The text is written for this file.
"""

import pytest

from citation_verifier import Source, check_document
from citation_verifier.verify import FAIL, OK

MANUAL = Source.from_text(
    "manual.md",
    """
# Reading room manual

## 4. Desks and trolleys

A reader may keep a desk for four hours when others are waiting.[^1] A trolley
carries up to 40 kg of books between the floors.

The yearly inventory of the collection closes on 03/04/2026.

The head librarian said that every reader signs the register. The archivist
said that manuscripts are never left on a desk overnight.

[^1]: On the eve of a public holiday the room closes at 17:00.
""",
)
MANUAL_IN_PORTUGUESE = Source.from_text(
    "manual-pt.md",
    "O leitor pode ficar com uma mesa por quatro horas quando há outros leitores à espera.",
)


def status_of(quoted, source):
    [result] = check_document(f'The manual says "{quoted}"', [source])
    return result.status


@pytest.mark.parametrize(
    ("source", "as_the_source_has_it", "changed"),
    [
        pytest.param(
            MANUAL,
            "A trolley carries up to 40 kg of books between the floors.",
            "A trolley carries up to 40 lb of books between the floors.",
            id="unit-changed-with-its-number-kept",
        ),
        pytest.param(
            MANUAL,
            "The yearly inventory of the collection closes on 03/04/2026.",
            "The yearly inventory of the collection closes on 04/03/2026.",
            id="day-and-month-swapped",
        ),
        pytest.param(
            MANUAL,
            "The yearly inventory of the collection closes on 03/04/2026.",
            "The yearly inventory of the collection closes on 3 April 2026.",
            id="the-same-date-written-out",
        ),
        pytest.param(
            MANUAL_IN_PORTUGUESE,
            "O leitor pode ficar com uma mesa por quatro horas quando há outros leitores à espera.",
            "A reader may keep a desk for four hours when other readers are waiting.",
            id="translation-presented-as-a-quotation",
        ),
    ],
)
def test_a_change_the_set_has_no_example_of_still_fails(source, as_the_source_has_it, changed):
    assert status_of(as_the_source_has_it, source) == OK
    assert status_of(changed, source) == FAIL


@pytest.mark.parametrize(
    "document",
    [
        pytest.param(
            'The manual says "On the eve of a public holiday the room closes at 17:00."',
            id="footnote-quoted-as-the-main-text",
        ),
        pytest.param(
            'The manual does not ask that "every reader signs the register".',
            id="sentence-around-it-says-the-opposite",
        ),
        pytest.param(
            'The head librarian said that "manuscripts are never left on a desk overnight".',
            id="words-of-one-person-given-to-another",
        ),
        pytest.param(
            'Section 9 of the manual says "A reader may keep a desk for four hours when others are waiting."',
            id="wrong-section-number-next-to-it",
        ),
    ],
)
def test_what_is_wrong_outside_the_quoted_words_is_not_seen(document):
    [result] = check_document(document, [MANUAL])
    assert result.status == OK


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            "The cold room is kept at \N{MINUS SIGN}5 degrees Celsius at all times of the year.",
            "5 degrees Celsius at all times of the year",
            id="minus-sign-before-the-first-number",
        ),
        pytest.param(
            "The freezer is kept at -18 degrees Celsius at all times of the year.",
            "18 degrees Celsius at all times of the year",
            id="hyphen-used-as-a-minus-sign",
        ),
        pytest.param(
            "An adjustment of -$250 was booked against the travel budget of the unit.",
            "$250 was booked against the travel budget of the unit",
            id="minus-sign-before-an-amount",
        ),
        pytest.param(
            "The balance of the account at the end of November was 1,200.00- and it was cleared.",
            "The balance of the account at the end of November was 1,200.00",
            id="minus-sign-after-the-last-number",
        ),
        pytest.param(
            "Revenue changed by +5 percent compared with the same quarter of last year.",
            "5 percent compared with the same quarter of last year",
            id="plus-sign",
        ),
        pytest.param(
            "The reading was <10 parts per million in every sample that was taken.",
            "10 parts per million in every sample that was taken",
            id="less-than-sign",
        ),
        pytest.param(
            "In total ~200 employees took part in the survey this year.",
            "200 employees took part in the survey this year",
            id="sign-for-about",
        ),
        pytest.param(
            "The surcharge on late payments is 5% of the amount.",
            "The surcharge on late payments is 5",
            id="percent-sign-after-the-last-number",
        ),
    ],
)
def test_a_sign_next_to_the_number_at_the_edge_of_a_quotation_is_not_seen(in_the_source, quoted):
    # The quotation begins right after the sign, or ends right before it: its
    # words are in the source, and the number it shows is not the number there.
    assert status_of(quoted, Source.from_text("ledger.md", in_the_source)) == OK


def test_the_same_sign_inside_a_quotation_is_compared():
    freezer = Source.from_text("rules.md", "The freezer is kept at -18 degrees Celsius at all times of the year.")

    assert status_of("The freezer is kept at -18 degrees Celsius at all times", freezer) == OK
    assert status_of("The freezer is kept at 18 degrees Celsius at all times", freezer) == FAIL


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            "The cleaner is diluted at 1:5 with water before every use.",
            "The cleaner is diluted at 1.5 with water before every use.",
            id="ratio-quoted-as-a-decimal",
        ),
        pytest.param(
            "The tank is filled at 3.5 bar before the test starts.",
            "The tank is filled at 3:5 bar before the test starts.",
            id="decimal-quoted-as-a-ratio",
        ),
        pytest.param(
            "The dose is 1.000 mg per day for an adult of that weight.",
            "The dose is 1,000 mg per day for an adult of that weight.",
            id="decimal-point-quoted-as-a-thousands-mark",
        ),
    ],
)
def test_one_mark_between_two_digits_is_read_like_another(in_the_source, quoted):
    # A point, a comma and a colon between two digits are compared alike: the
    # price of reading 10,000 and 10.000 as one number, whatever the language.
    assert status_of(quoted, Source.from_text("sheet.md", in_the_source)) == OK
