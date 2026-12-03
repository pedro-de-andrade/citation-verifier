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

A second reading of the whole project, made apart from the first, added a
fourth list. It holds more quotations that pass and should not, and faithful
quotations that fail because of the way their source is typeset. They are
kept here for the same two reasons.

A run on real documents, made before the project was published, added a
fifth list. It holds what the tool reads and is not a quotation, a string in
quotation marks inside code, and two false alarms of the rule that a
quotation may not cut a word. No rule covers them yet either.

The text is written for this file.
"""

import pytest

from citation_verifier import Source, check_document
from citation_verifier.verify import FAIL, OK, SHORT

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


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            "The quarter closed with a net result of (3,400.00) in the consolidated accounts.",
            "The quarter closed with a net result of 3,400.00 in the consolidated accounts",
            id="parentheses-left-out",
        ),
        pytest.param(
            "The quarter closed with a net result of 3,400.00 in the consolidated accounts.",
            "The quarter closed with a net result of (3,400.00) in the consolidated accounts",
            id="parentheses-added",
        ),
        pytest.param(
            "The adjustment for the period was (450) euros in the cost center.",
            "The adjustment for the period was 450 euros in the cost center",
            id="whole-number",
        ),
    ],
)
def test_a_negative_amount_written_in_parentheses_is_read_as_the_amount(in_the_source, quoted):
    # Parentheses are punctuation, and punctuation is not compared. In a
    # statement of accounts they are the sign: the amount is negative.
    assert status_of(quoted, Source.from_text("accounts.md", in_the_source)) == OK


def test_the_same_amount_with_a_minus_sign_is_compared():
    accounts = Source.from_text(
        "accounts.md", "The quarter closed with a net result of -3,400.00 in the consolidated accounts."
    )

    assert status_of("The quarter closed with a net result of 3,400.00 in the consolidated accounts", accounts) == FAIL


@pytest.mark.parametrize(
    "space",
    [
        pytest.param(" ", id="space"),
        pytest.param("\N{NO-BREAK SPACE}", id="no-break-space"),
        pytest.param("\N{NARROW NO-BREAK SPACE}", id="narrow-no-break-space"),
        pytest.param("\N{THIN SPACE}", id="thin-space"),
    ],
)
def test_a_number_grouped_by_a_space_can_be_cut_at_the_space(space):
    # A space inside a number reads like the space between two numbers, so
    # nothing holds the groups together. "test_whole_words.py" has the same
    # cut at a comma, which is refused.
    payment = Source.from_text(
        "rules.md", f"A second signature is required for every payment above 25{space}000 euros in the year."
    )

    assert status_of("A second signature is required for every payment above 25", payment) == OK


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            "Each sample holds about 10\N{SUPERSCRIPT SIX} cells per millilitre of the culture.",
            "Each sample holds about 106 cells per millilitre of the culture",
            id="exponent-read-as-one-more-digit",
        ),
        pytest.param(
            "The transmitter must not exceed 10 mW of radiated power at any time.",
            "The transmitter must not exceed 10 MW of radiated power at any time",
            id="unit-that-changes-by-a-capital-letter",
        ),
        pytest.param(
            "The grid is laid out as 2*3 panels on each side of the roof.",
            "The grid is laid out as 23 panels on each side of the roof",
            id="asterisk-between-two-digits",
        ),
        pytest.param(
            "Every booking needs a non\N{EN DASH}refundable deposit of fifty euros in advance.",
            "refundable deposit of fifty euros in advance",
            id="compound-written-with-a-dash-cut-after-it",
        ),
    ],
)
def test_a_change_that_the_compared_text_does_not_keep_passes(in_the_source, quoted):
    # The text that is compared has no raised digits, no capital letters and
    # no asterisks. And only a hyphen holds a compound together: a dash typed
    # in its place stands between two words, like a dash between two clauses.
    assert status_of(quoted, Source.from_text("sheet.md", in_the_source)) == OK


DEPOSIT = "The deposit is returned in full\N{EM DASH}unless the room is left damaged by the guest."
STEPS = (
    "Before filing:\n"
    "- Check that the receipt is itemized by the supplier.\n"
    "- File the claim within ten days of the trip."
)
NUMBERED_STEPS = (
    "Before filing:\n"
    "1. Check that the receipt is itemized by the supplier.\n"
    "2. File the claim within ten days of the trip."
)
BOTH_STEPS = "Check that the receipt is itemized by the supplier. File the claim within ten days of the trip"
BLOCK_QUOTE = "> Each member may borrow six items at a time{}and keep them for twenty-one days."
LOAN = "Each member may borrow six items at a time and keep them for twenty-one days"


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            DEPOSIT,
            "The deposit is returned in full, unless the room is left damaged by the guest",
            id="dash-quoted-as-a-comma",
        ),
        pytest.param(
            DEPOSIT,
            "The deposit is returned in full unless the room is left damaged by the guest",
            id="dash-left-out",
        ),
        pytest.param(STEPS, BOTH_STEPS, id="two-items-of-a-list-quoted-as-one-passage"),
        pytest.param(NUMBERED_STEPS, BOTH_STEPS, id="two-numbered-items-quoted-as-one-passage"),
        pytest.param(
            r"Rooms marked with \* are closed on the eve of a public holiday.",
            "Rooms marked with * are closed on the eve of a public holiday",
            id="backslash-that-markdown-writes-before-a-character",
        ),
        pytest.param(
            "The R&amp;D team reviews every request within five working days.",
            "The R&D team reviews every request within five working days",
            id="entity-in-a-markdown-source",
        ),
        pytest.param(BLOCK_QUOTE.format("\n> "), LOAN, id="block-quote-mark-in-the-middle-of-a-passage"),
        pytest.param(
            "Loans last twenty-one days for every member.<br>Renewals are free of charge.",
            "Loans last twenty-one days for every member. Renewals are free of charge",
            id="line-break-tag-in-a-markdown-source",
        ),
        pytest.param(
            "Vehicles must not exceed 10 km/h inside the loading yard.",
            "Vehicles must not exceed 10km/h inside the loading yard",
            id="unit-glued-to-its-number",
        ),
    ],
)
def test_a_faithful_quotation_fails_for_the_way_its_source_is_typeset(in_the_source, quoted):
    # The words are the words of the source. What differs is something the
    # compared text keeps: a dash between two words, the marker or the number
    # of a list item, what Markdown writes for itself, the space before a unit.
    assert status_of(quoted, Source.from_text("rules.md", in_the_source)) == FAIL


@pytest.mark.parametrize(
    ("in_the_source", "quoted"),
    [
        pytest.param(
            DEPOSIT,
            "The deposit is returned in full - unless the room is left damaged by the guest",
            id="dash-quoted-as-a-hyphen-between-spaces",
        ),
        pytest.param(STEPS, "Check that the receipt is itemized by the supplier", id="one-item-of-the-list"),
        pytest.param(NUMBERED_STEPS, "File the claim within ten days of the trip", id="one-numbered-item"),
        pytest.param(BLOCK_QUOTE.format(" "), LOAN, id="block-quote-on-one-line"),
    ],
)
def test_the_same_sources_pass_when_the_typesetting_is_not_in_the_way(in_the_source, quoted):
    assert status_of(quoted, Source.from_text("rules.md", in_the_source)) == OK


GUIDE = Source.from_text(
    "guide.md",
    """
# Front desk guide

Refunds for cancelled reservations of the reading room are paid within ten days.

RF-Refunds are paid to the card that was used for the purchase.

RF - Refund requests are answered by the front desk within two working days.

Set the field `status` to closed before the claim is archived for the year.

A claim is returned to the employee when the receipt is missing or cannot be read.
""",
)
A_VALUE_IN_A_COMMAND = 'reason = "returned to the employee for a missing receipt"'


@pytest.mark.parametrize(
    "document",
    [
        pytest.param(f"Filter the queue with `{A_VALUE_IN_A_COMMAND}` first.", id="code-span"),
        pytest.param(
            f"Filter the queue first:\n\n```sql\nSELECT * FROM claims WHERE {A_VALUE_IN_A_COMMAND};\n```\n",
            id="fenced-block",
        ),
        pytest.param(
            f"Filter the queue first:\n\n    SELECT * FROM claims WHERE {A_VALUE_IN_A_COMMAND};\n",
            id="indented-block",
        ),
    ],
)
def test_a_string_in_quotation_marks_inside_code_is_read_as_a_quotation(document):
    # It quotes no source: it is a value in a command. The tool reads every
    # stretch between double quotation marks, and one this long fails.
    [result] = check_document(document, [GUIDE])
    assert (result.status, result.text) == (FAIL, "returned to the employee for a missing receipt")


def test_a_short_string_inside_code_is_counted_and_not_judged():
    [result] = check_document('Filter the queue with `status = "closed"` first.', [GUIDE])
    assert result.status == SHORT


@pytest.mark.parametrize(
    ("document", "status"),
    [
        pytest.param(
            'The guide says `"A claim is returned to the employee when the receipt is missing"`.',
            OK,
            id="citation-written-as-code",
        ),
        pytest.param(
            'The guide says `"A claim is returned to the manager when the receipt is missing"`.',
            FAIL,
            id="invented-citation-written-as-code",
        ),
        pytest.param(
            'The guide says "Set the field `status` to closed before the claim is archived for the year."',
            OK,
            id="code-span-inside-a-quotation",
        ),
    ],
)
def test_what_a_rule_that_skips_code_would_have_to_keep_reading(document, status):
    # Why no rule skips code yet. A citation may be set as code, and the
    # second one is invented: skipped, it would pass unread. And a code span
    # inside a quotation is part of the quotation.
    [result] = check_document(document, [GUIDE])
    assert result.status == status


@pytest.mark.parametrize(
    ("quoted", "status"),
    [
        pytest.param("Refunds for cancelled reservations of the rea...", FAIL, id="cut-inside-a-word"),
        pytest.param(
            "Refunds for cancelled reservations of the rea\N{HORIZONTAL ELLIPSIS}",
            FAIL,
            id="cut-inside-a-word-with-the-one-character-mark",
        ),
        pytest.param("Refunds for cancelled reservations of the rea ...", FAIL, id="space-before-the-mark"),
        pytest.param("Refunds for cancelled reservations of the...", OK, id="cut-between-two-words"),
    ],
)
def test_a_title_shortened_inside_a_word_fails(quoted, status):
    # The way a screen shortens a long title. The omission mark says that the
    # text was cut, but the cut falls inside "reading", and a fragment may not
    # end inside a word, whatever follows it.
    assert status_of(quoted, GUIDE) == status


@pytest.mark.parametrize(
    ("quoted", "status"),
    [
        pytest.param("Refunds are paid to the card that was used for the purchase", FAIL, id="without-its-code"),
        pytest.param("RF-Refunds are paid to the card that was used for the purchase", OK, id="with-its-code"),
        pytest.param(
            "Refund requests are answered by the front desk within two working days",
            OK,
            id="spaces-around-the-hyphen",
        ),
    ],
)
def test_a_label_glued_to_its_code_by_a_hyphen_is_one_word(quoted, status):
    # "RF-Refunds" is read like "non-refundable": one word, and a quotation
    # may not begin in the middle of it. With spaces around the hyphen the
    # code and the label are two words.
    assert status_of(quoted, GUIDE) == status
