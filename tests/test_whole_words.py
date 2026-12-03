"""A quotation may not begin or end inside a word or a number of the source."""

import random
import unicodedata

import pytest

from citation_verifier import Source, check_document
from citation_verifier.normalize import normalize, normalize_with_joins
from citation_verifier.verify import FAIL, OK


def judge(source_text, quoted):
    source = Source.from_text("rules.md", source_text)
    [result] = check_document(f'The summary says "{quoted}" about it.', [source])
    return result


@pytest.mark.parametrize(
    "source_text, quoted",
    [
        pytest.param(
            "Unapproved claims are returned to the employee within five working days.",
            "approved claims are returned to the employee",
            id="starts-inside-a-word",
        ),
        pytest.param(
            "The claim is approved by the managers of both cost centers.",
            "The claim is approved by the manager",
            id="ends-inside-a-word",
        ),
        pytest.param(
            "The nightly rate must not exceed 180 euros per night in any city.",
            "The nightly rate must not exceed 18",
            id="ends-inside-a-run-of-digits",
        ),
        pytest.param(
            "The nightly rate must not exceed 180 euros per night in any city of the country.",
            "80 euros per night in any city of the country",
            id="starts-inside-a-run-of-digits",
        ),
        pytest.param(
            "The finance director also approves every claim above 2,000 euros.",
            "The finance director also approves every claim above 2",
            id="thousands-separator",
        ),
        pytest.param(
            "The surcharge must not be higher than 3.5 percent of the fare.",
            "The surcharge must not be higher than 3",
            id="decimal-point",
        ),
        pytest.param(
            "The service desk closes every weekday at 10:30 in the morning.",
            "The service desk closes every weekday at 10",
            id="time-of-day",
        ),
        pytest.param(
            "The offer remains valid for bookings made until 10/12/2026 only.",
            "The offer remains valid for bookings made until 10/12",
            id="date",
        ),
        pytest.param(
            "Travel must always be booked 10-20 days before departure through the agency.",
            "Travel must always be booked 10",
            id="range-of-numbers",
        ),
        pytest.param(
            "Travel must always be booked 10\N{EN DASH}20 days before departure through the agency.",
            "Travel must always be booked 10",
            id="range-of-numbers-with-an-en-dash",
        ),
        pytest.param(
            "Deposits are non-refundable after thirty days from the booking.",
            "refundable after thirty days from the booking",
            id="hyphenated-word",
        ),
        pytest.param(
            "Deposits are **non**-refundable after thirty days from the booking.",
            "refundable after thirty days from the booking",
            id="hyphenated-word-with-emphasis",
        ),
        pytest.param(
            "A standard loan of equipment lasts twenty-one days and can be renewed twice.",
            "A standard loan of equipment lasts twenty",
            id="number-written-in-words",
        ),
    ],
)
def test_a_quotation_that_cuts_a_word_or_a_number_fails(source_text, quoted):
    assert judge(source_text, quoted).status == FAIL


@pytest.mark.parametrize(
    "source_text, quoted",
    [
        pytest.param(
            "The rule is strict\N{EM DASH}no exceptions apply to senior managers either.",
            "no exceptions apply to senior managers either",
            id="after-a-dash-with-no-spaces",
        ),
        pytest.param(
            "Rules:\n- Every claim needs an itemized receipt from the supplier.\n- Late claims are refused.",
            "Every claim needs an itemized receipt from the supplier",
            id="list-item",
        ),
        pytest.param(
            "Revenue reached five million euros in 2024, 12 percent above the target.",
            "Revenue reached five million euros in 2024",
            id="number-followed-by-a-comma-and-another-number",
        ),
        pytest.param(
            "| Maximum nightly hotel rate in euros | 180 | 220 |",
            "Maximum nightly hotel rate in euros",
            id="table-cell",
        ),
        pytest.param(
            "The discount must not exceed 15% of the list price in any case.",
            "The discount must not exceed 15",
            id="number-without-its-percent-sign",
        ),
        pytest.param(
            "The fee is US$250 per participant and covers all materials.",
            "250 per participant and covers all materials",
            id="number-without-its-currency",
        ),
        pytest.param(
            "Written approval by the manager and/or the director is required for travel.",
            "Written approval by the manager and",
            id="before-a-slash-between-words",
        ),
        pytest.param(
            "Step 2-Submit the claim within ten days of the trip.",
            "Submit the claim within ten days of the trip",
            id="label-and-sentence-joined-by-a-hyphen",
        ),
        pytest.param(
            "Month-end closing runs faster with Acme Books\N{TRADE MARK SIGN} than by hand.",
            "Month-end closing runs faster with Acme Books",
            id="before-a-trademark-sign",
        ),
        pytest.param(
            "Claims above 2,000 euros also require approval from the finance director.",
            "Claims above 2,000 euros also require approval",
            id="whole-number",
        ),
        pytest.param(
            "Deposits are non-refundable after thirty days from the booking.",
            "Deposits are non-refundable after thirty days",
            id="whole-hyphenated-word",
        ),
    ],
)
def test_a_quotation_cut_between_words_passes(source_text, quoted):
    assert judge(source_text, quoted).status == OK


def test_the_closest_passage_shows_the_word_that_was_cut():
    result = judge(
        "Unapproved claims are returned to the employee within five working days.",
        "approved claims are returned to the employee",
    )
    assert result.closest.text == "unapproved claims are returned to the employee"
    assert result.closest.inside_word
    assert result.closest.score == 0.97


def test_the_closest_passage_shows_the_whole_word_however_many_letters_were_cut():
    # An odd count on each side: three letters cut at the front, one at the back.
    front = judge(
        "Deposits are nonrefundable after thirty days from the booking.",
        "refundable after thirty days from the booking",
    )
    assert front.closest.text == "nonrefundable after thirty days from the booking"

    back = judge(
        "The claim is approved by the managers of both cost centers.",
        "The claim is approved by the manager",
    )
    assert back.closest.text == "the claim is approved by the managers"


def test_the_closest_passage_shows_the_number_in_full():
    result = judge(
        "The finance director also approves every claim above 2,000 euros.",
        "The finance director also approves every claim above 2",
    )
    assert result.closest.text == "the finance director also approves every claim above 2 000"
    assert result.closest.inside_word


def test_an_altered_quotation_is_not_reported_as_cut():
    result = judge(
        "Claims above 2,000 euros also require approval from the finance director.",
        "Claims above 5,000 euros also require approval",
    )
    assert (result.status, result.closest.inside_word) == (FAIL, False)


def test_a_whole_occurrence_is_found_after_one_that_cuts_a_word():
    result = judge(
        "Unapproved claims are returned. Approved claims are paid in the next payroll run.",
        "approved claims are paid in the next payroll run",
    )
    assert result.status == OK


def test_an_omission_does_not_excuse_a_cut():
    result = judge(
        "Unapproved claims are returned to the employee. A claim can be filed again once, with the receipt.",
        "approved claims are returned to the employee ... A claim can be filed again once",
    )
    assert (result.status, result.fragments_missing) == (FAIL, 1)


def test_joins_do_not_change_the_text_that_is_compared():
    text, joins = normalize_with_joins("Above 2,000 it is non-refundable until 10/12.")
    assert text == normalize("Above 2,000 it is non-refundable until 10/12.")
    assert text == "above 2 000 it is non-refundable until 10/12"
    assert sorted(joins) == [text.index(" 000"), text.index("-refundable"), text.index("/12")]


def test_a_dash_between_words_is_never_a_join():
    for dash in ("\N{EM DASH}", "\N{EN DASH}", " - ", "--"):
        assert normalize_with_joins(f"strict{dash}no exceptions")[1] == frozenset()


def test_a_dash_joins_only_the_two_numbers_it_touches():
    text, joins = normalize_with_joins("booked 10\N{EN DASH}20 days ahead")
    assert (text, sorted(joins)) == ("booked 10-20 days ahead", [text.index("-")])
    for spaced in (" \N{EN DASH} ", " - ", "\N{EM DASH}"):
        assert normalize_with_joins(f"booked 10{spaced}20 days ahead") == ("booked 10-20 days ahead", frozenset())


def test_every_join_stands_between_two_letters_or_digits_whatever_the_text():
    alphabet = "ab12 .,:/-_*\n" + "\N{EM DASH}\N{EN DASH}\N{HYPHEN}\N{NO-BREAK SPACE}\N{SOFT HYPHEN}"
    draw = random.Random(7)
    for _ in range(2000):
        raw = "".join(draw.choice(alphabet) for _ in range(draw.randint(1, 24)))
        text, joins = normalize_with_joins(raw)
        assert not any(unicodedata.category(char) == "Co" for char in text), raw
        for position in joins:
            assert text[position] in " /-", raw
            assert text[position - 1].isalnum() and text[position + 1].isalnum(), raw


def test_writing_without_capitals_is_matched_as_before():
    signs = "甲乙丙丁戊己庚辛壬癸" * 4
    assert judge(f"規則：{signs}。", signs[3:37]).status == OK


def test_a_source_given_as_normalized_text_has_no_joins():
    source = Source(name="plain.md", text="claims above 2 000 euros need approval")
    assert source.find("claims above 2") == 0
    assert source.find("laims above 2 000") == -1
