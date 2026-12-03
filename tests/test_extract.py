"""Finding quoted passages, setting aside marks that do not pair, splitting at omissions."""

import time

import pytest

from citation_verifier.extract import (
    BETWEEN_QUOTATIONS,
    UNPAIRED_MARK,
    Quote,
    extract_quotes,
    split_fragments,
)

# Written by name: a curly mark and a straight one are easy to confuse on screen.
OPEN, CLOSE = "\N{LEFT DOUBLE QUOTATION MARK}", "\N{RIGHT DOUBLE QUOTATION MARK}"
ELLIPSIS = "\N{HORIZONTAL ELLIPSIS}"


def test_straight_and_curly_quotations_are_found_with_their_line():
    document = (
        "Intro without quotations.\n"
        'The note says "claims are paid in the next payroll run".\n'
        "\n"
        f"It adds {OPEN}foreign amounts use the rate on the receipt date{CLOSE} too."
    )
    assert extract_quotes(document) == [
        Quote(2, "claims are paid in the next payroll run"),
        Quote(4, "foreign amounts use the rate on the receipt date"),
    ]


def test_a_short_quoted_term_does_not_shift_the_pairs_after_it():
    line = 'Set "Status" to closed, as in "the claim is closed once payroll confirms payment".'
    assert extract_quotes(line) == [
        Quote(1, "Status"),
        Quote(1, "the claim is closed once payroll confirms payment"),
    ]


def test_straight_marks_inside_a_curly_pair_belong_to_the_quotation():
    line = f'{OPEN}form "T-1" is mandatory for every trip abroad{CLOSE}'
    assert extract_quotes(line) == [Quote(1, 'form "T-1" is mandatory for every trip abroad')]


def test_a_mark_without_a_partner_is_an_artifact():
    line = 'The note says "the claim is closed once payroll'
    assert extract_quotes(line) == [Quote(1, '"the claim is closed once payroll', UNPAIRED_MARK)]


def test_a_quotation_that_goes_on_to_the_next_line_leaves_a_mark_on_each_line():
    # The first of the two marks is the first character of its line.
    document = '"the claim is closed once payroll\nconfirms that the payment was made"'
    assert extract_quotes(document) == [
        Quote(1, '"the claim is closed once payroll', UNPAIRED_MARK),
        Quote(2, '"', UNPAIRED_MARK),
    ]


def test_a_stray_mark_makes_the_gap_an_artifact_instead_of_a_quotation():
    line = 'A 5" tablet is listed as "office equipment under the annex"'
    assert extract_quotes(line) == [
        Quote(1, "tablet is listed as", BETWEEN_QUOTATIONS),
        Quote(1, '"', UNPAIRED_MARK),
    ]


def test_a_curly_mark_left_open_does_not_swallow_the_quotation_after_it():
    line = (
        f"It says {OPEN}the claim is closed once payroll, and then "
        f"{OPEN}the receipt must be itemized by the supplier{CLOSE}."
    )
    assert extract_quotes(line) == [
        Quote(1, "the receipt must be itemized by the supplier"),
        Quote(1, line[line.index(OPEN):], UNPAIRED_MARK),
    ]


def test_a_line_full_of_opening_marks_is_read_once():
    # Every opening mark used to be tried against the rest of the line.
    line = f"{OPEN}some words between the marks " * 20_000
    started = time.perf_counter()
    assert [quote.artifact for quote in extract_quotes(line)] == [UNPAIRED_MARK]
    assert time.perf_counter() - started < 5


def test_an_empty_pair_is_not_a_quotation():
    assert extract_quotes('He typed "" and left the field " " blank.') == []


@pytest.mark.parametrize(
    "inner",
    [
        pytest.param("...and is not accepted on its own", id="opens-with-an-omission"),
        pytest.param("(annex B) lists the limit for every city", id="opens-with-a-bracket"),
        pytest.param("Check the following before filing:", id="ends-with-a-colon"),
        pytest.param("the nightly rate must not exceed 180 euros.", id="ends-with-a-period"),
    ],
)
def test_a_real_quotation_is_never_set_aside_for_its_punctuation(inner):
    assert extract_quotes(f'He wrote "{inner}" in the memo.') == [Quote(1, inner)]


@pytest.mark.parametrize(
    "mark",
    [
        "...", ELLIPSIS, "[...]", "(...)", f"[{ELLIPSIS}]", f"({ELLIPSIS})", "....", "[ ... ]",
        ". . .", ". . . .", "[. . .]", "( . . . )", ".\N{NO-BREAK SPACE}.\N{NO-BREAK SPACE}.",
    ],
)
def test_every_omission_mark_splits_a_quotation(mark):
    text = (
        f"claims are reimbursed in the next payroll run {mark} "
        "at the exchange rate on the date of the receipt"
    )
    assert split_fragments(text, 30) == [
        "claims are reimbursed in the next payroll run",
        "at the exchange rate on the date of the receipt",
    ]


@pytest.mark.parametrize(
    "between",
    [
        pytest.param(". .", id="two-dots"),
        pytest.param(".  .  .", id="dots-two-spaces-apart"),
        pytest.param(". Then.", id="full-stops-of-short-sentences"),
        pytest.param("A. B. C.", id="initials"),
    ],
)
def test_dots_that_are_not_an_omission_mark_do_not_split(between):
    text = f"claims are reimbursed in the next payroll run {between} at the rate on the receipt"
    assert len(split_fragments(text, 30)) == 1


def test_a_quotation_that_opens_with_spaced_dots_is_not_taken_for_a_gap():
    line = 'It says ". . . and is not accepted on its own (" and stops.'
    assert extract_quotes(line) == [Quote(1, ". . . and is not accepted on its own (")]


def test_a_short_fragment_is_kept_next_to_one_that_is_long_enough():
    text = "Nobody may approve ... their own claim, and claims above the limit need the director"
    assert split_fragments(text, 30) == [
        "nobody may approve",
        "their own claim and claims above the limit need the director",
    ]


def test_a_quotation_made_only_of_short_fragments_has_nothing_to_check():
    assert split_fragments("too short ... also short", 30) == []


def test_fragments_are_not_added_up_to_reach_the_minimum_length():
    text = "the approval of the manager ... and of the director"
    assert len(text) >= 30
    assert split_fragments(text, 30) == []


def test_length_is_measured_after_normalization():
    text = "**Paid** -- (yes); [approved]!!!"
    assert len(text) >= 30
    assert split_fragments(text, 30) == []


def test_a_long_run_of_spaces_inside_a_quotation_is_read_once():
    # The omission pattern used to swallow the spaces around a mark, which made
    # a long run of spaces quadratic.
    text = "start of a quotation that is long enough" + " " * 200_000 + "end"
    started = time.perf_counter()
    assert split_fragments(text, 30) == ["start of a quotation that is long enough end"]
    assert time.perf_counter() - started < 5
