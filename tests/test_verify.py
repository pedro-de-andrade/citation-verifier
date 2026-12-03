"""The status each kind of quotation receives."""

import pytest

from citation_verifier import Source, check_document
from citation_verifier.extract import UNPAIRED_MARK
from citation_verifier.verify import ARTIFACT, BRACKETED, FAIL, OK, SHORT, STITCHED, count_statuses

# Written by name: a curly mark and a straight one are easy to confuse on screen.
OPEN, CLOSE = "\N{LEFT DOUBLE QUOTATION MARK}", "\N{RIGHT DOUBLE QUOTATION MARK}"

RULES = Source.from_text(
    "rules.md",
    """
# Lending rules

Members may borrow up to six items at a time, and each loan lasts
twenty-one days. A loan can be renewed twice unless another member has
reserved the item.

Late returns pause the card until the item is back. Lost items are charged
at the replacement price listed in the catalogue.
""",
)
FEES = Source.from_text(
    "fees.md",
    "Printing costs ten cents per page, and scanning to e-mail is free of charge.",
)


def judge(quoted, **options):
    [result] = check_document(f"The summary says {quoted} about it.", [RULES, FEES], **options)
    return result


def test_a_literal_quotation_is_ok_and_names_its_source():
    result = judge('"Late returns pause the card until the item is back."')
    assert (result.status, result.found_in) == (OK, ("rules.md",))


def test_typography_and_case_do_not_fail_a_faithful_quotation():
    result = judge(f"{OPEN}LATE RETURNS pause the *card* until the item is back{CLOSE}")
    assert result.status == OK


def test_a_quotation_may_cross_a_line_break_of_the_source():
    assert judge('"each loan lasts twenty-one days"').status == OK


def test_fragments_in_one_source_in_the_order_quoted_are_ok():
    result = judge(
        '"Members may borrow up to six items at a time ... '
        'A loan can be renewed twice unless another member has reserved the item."'
    )
    assert (result.status, result.fragments_checked) == (OK, 2)


def test_fragments_in_another_order_are_stitched():
    result = judge(
        '"A loan can be renewed twice unless another member has reserved the item [...] '
        'Members may borrow up to six items at a time"'
    )
    assert (result.status, result.found_in) == (STITCHED, ("rules.md",))


def test_fragments_from_different_sources_are_stitched():
    result = judge(
        '"Late returns pause the card until the item is back \N{HORIZONTAL ELLIPSIS} '
        'scanning to e-mail is free of charge"'
    )
    assert (result.status, result.found_in) == (STITCHED, ("rules.md", "fees.md"))


def test_an_altered_quotation_fails_with_the_passage_it_came_from():
    result = judge('"Members may borrow up to ten items at a time"')
    assert result.status == FAIL
    assert result.not_found == "members may borrow up to ten items at a time"
    assert result.closest.source == "rules.md"
    assert result.closest.text == "members may borrow up to six items at a time"
    assert 0.9 < result.closest.score < 1


def test_an_invented_quotation_fails_with_no_candidate():
    result = judge('"Every visitor receives a printed map of the building at the entrance."')
    assert (result.status, result.closest) == (FAIL, None)


def test_a_failure_reports_the_fragment_that_is_missing_not_the_first_one_quoted():
    result = judge(
        '"Members may borrow up to six items at a time ... '
        'a loan can be renewed five times by any member"'
    )
    assert result.status == FAIL
    assert (result.fragments_checked, result.fragments_missing) == (2, 1)
    assert result.not_found == "a loan can be renewed five times by any member"


def test_a_quoted_term_is_short_even_when_the_source_has_it():
    assert judge('"up to six items"').status == SHORT


def test_the_minimum_length_can_be_changed_for_experiments():
    assert judge('"up to six items"', min_length=10).status == OK


def test_a_quotation_with_no_fragment_long_enough_is_short_whatever_it_adds_up_to():
    assert judge('"Lost items are charged ... listed in the catalogue"').status == SHORT


def test_a_short_fragment_next_to_a_long_one_is_looked_for_too():
    result = judge('"Lost items ... are charged at the replacement price listed in the catalogue"')
    assert (result.status, result.fragments_checked) == (OK, 2)


def test_a_short_fragment_that_no_source_has_fails_the_quotation():
    result = judge('"Lost items are charged at the replacement price listed in the catalogue ... plus a fee"')
    assert result.status == FAIL
    assert (result.fragments_checked, result.fragments_missing) == (2, 1)
    assert (result.not_found, result.closest) == ("plus a fee", None)


def test_a_short_fragment_taken_from_before_the_passage_is_stitched():
    result = judge('"Late returns pause the card until the item is back ... up to six items"')
    assert (result.status, result.found_in) == (STITCHED, ("rules.md",))


@pytest.mark.parametrize(
    ("quoted", "status"),
    [
        pytest.param("Members may borrow up to six items at a time ... twenty-one days", OK, id="at-the-end"),
        pytest.param(
            "Late returns ... until the item is back. Lost items are charged at the replacement price",
            OK,
            id="at-the-start",
        ),
        pytest.param(
            "Members may borrow up to six items at a time ... a loan ... reserved the item",
            OK,
            id="in-the-middle-and-at-the-end",
        ),
        pytest.param(
            "Members may borrow up to six items at a time ... TWENTY-ONE days!",
            OK,
            id="another-case-and-punctuation",
        ),
        pytest.param(
            "Members may borrow up to six items at a time ... thirty-one days",
            FAIL,
            id="number-changed-in-the-short-fragment",
        ),
        pytest.param(
            "Late returns pause the card until the item is back ... placement price",
            FAIL,
            id="short-fragment-cut-inside-a-word",
        ),
        pytest.param(
            "Late returns pause the card until the item is back ... etc.",
            FAIL,
            id="a-word-of-whoever-quotes-inside-the-marks",
        ),
        pytest.param(
            "They ... are charged at the replacement price listed in the catalogue",
            FAIL,
            id="a-pronoun-of-whoever-quotes-inside-the-marks",
        ),
    ],
)
def test_every_fragment_of_a_quotation_long_enough_to_judge_has_to_be_found(quoted, status):
    assert judge(f'"{quoted}"').status == status


def test_marks_that_do_not_pair_are_counted_apart_and_not_judged():
    [result] = check_document('The summary says "late returns pause the card', [RULES])
    assert (result.status, result.reason) == (ARTIFACT, UNPAIRED_MARK)


def test_counts_cover_every_status_in_a_fixed_order():
    document = (
        'First "Late returns pause the card until the item is back" and "six items".\n'
        'Then "Members may borrow up to ten items at a time" and an open "mark.\n'
    )
    counts = count_statuses(check_document(document, [RULES, FEES]))
    assert list(counts.items()) == [
        (OK, 1), (BRACKETED, 0), (STITCHED, 0), (FAIL, 1), (SHORT, 1), (ARTIFACT, 1),
    ]
