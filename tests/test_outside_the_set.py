"""What the second labelling said the labelled set does not cover.

The reviewer who labelled the set of ``evaluation/`` a second time also listed
kinds of wrong quotation that the set has no example of. The first list holds
the ones the tool reports as ``fail`` all the same. The second holds what it
cannot see: the quoted words are in the source, and what is wrong lies outside
them. Those pass, and the README says so. Text struck out and quoted as
current is on that list too, and has its case in ``test_false_alarms.py``.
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
