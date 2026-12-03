"""Finding quoted passages, setting aside marks that do not pair, splitting at omissions."""

import time

import pytest

from citation_verifier.extract import (
    BETWEEN_QUOTATIONS,
    MAX_LINES,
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


CLOSED_ONCE_PAID = "the claim is closed once payroll confirms that the payment was made"


def test_a_quotation_goes_on_to_the_next_line_of_its_paragraph():
    document = (
        'The note says "the claim is closed once payroll\n'
        'confirms that the payment was made" and no more.'
    )
    # It is reported once, at the line where it opens.
    assert extract_quotes(document) == [Quote(1, CLOSED_ONCE_PAID)]


def test_a_quotation_that_is_the_whole_text_goes_on_too():
    # The first of the two marks is the first character of its line.
    document = '"the claim is closed once payroll\nconfirms that the payment was made"'
    assert extract_quotes(document) == [Quote(1, CLOSED_ONCE_PAID)]


def test_a_quotation_may_run_over_several_lines_and_share_a_line_with_the_next_one():
    document = (
        'It says "the claim is closed\n'
        "once payroll confirms\n"
        'that the payment was made", and then "the receipt must be\n'
        'itemized by the supplier" too.'
    )
    assert extract_quotes(document) == [
        Quote(1, CLOSED_ONCE_PAID),
        Quote(3, "the receipt must be itemized by the supplier"),
    ]


def test_a_curly_quotation_goes_on_to_the_next_line():
    document = (
        f"The note says {OPEN}the claim is closed once payroll\n"
        f"confirms that the payment was made{CLOSE} and no more."
    )
    assert extract_quotes(document) == [Quote(1, CLOSED_ONCE_PAID)]


def test_curly_marks_inside_a_straight_quotation_that_goes_on_belong_to_it():
    document = (
        'The note says "the claim is closed once payroll\n'
        f'confirms that the form {OPEN}T-1{CLOSE} was signed" and no more.'
    )
    assert extract_quotes(document) == [
        Quote(1, f"the claim is closed once payroll confirms that the form {OPEN}T-1{CLOSE} was signed")
    ]


def test_a_pair_of_marks_with_nothing_between_them_is_no_quotation_on_two_lines_either():
    assert extract_quotes(f"The field is left empty: {OPEN}\n{CLOSE} and no more.") == []
    assert extract_quotes(f'The field is left empty: {OPEN}{CLOSE} and "" too.') == []


@pytest.mark.parametrize(
    "first_line, second_line",
    [
        pytest.param('> The note says "the claim is closed once payroll', "> confirms", id="block-quote"),
        pytest.param('- The note says "the claim is closed once payroll', "  confirms", id="list-item"),
        pytest.param('    The note says "the claim is closed once payroll', "\tconfirms", id="indentation"),
        pytest.param('The note says "the claim is closed once payroll\r', "confirms", id="windows-line-ending"),
    ],
)
def test_what_the_next_line_brings_before_its_text_is_not_part_of_the_quotation(first_line, second_line):
    document = f'{first_line}\n{second_line} that the payment was made" and no more.'
    assert extract_quotes(document) == [Quote(1, CLOSED_ONCE_PAID)]


@pytest.mark.parametrize(
    "next_line",
    [
        pytest.param("", id="empty-line"),
        pytest.param("   ", id="blank-line"),
        pytest.param("## Payments", id="heading"),
        pytest.param("- another item of the list", id="list-item"),
        pytest.param("3. another item of the list", id="numbered-item"),
        pytest.param("| a cell | another cell |", id="table-row"),
        pytest.param("```", id="code-fence"),
        pytest.param("~~~", id="code-fence-of-tildes"),
        pytest.param("---", id="rule"),
    ],
)
def test_a_quotation_left_open_ends_with_its_paragraph(next_line):
    document = (
        'The note says "the claim is closed once payroll\n'
        f"{next_line}\n"
        'confirms that the payment was made" and no more.'
    )
    # Neither half was checked, and the report says so on both lines.
    assert extract_quotes(document) == [
        Quote(1, '"the claim is closed once payroll', UNPAIRED_MARK),
        Quote(3, '" and no more.', UNPAIRED_MARK),
    ]


def test_a_quotation_runs_over_a_fixed_number_of_lines_at_most():
    one_more_line = "and then the claim waits for one more day\n"
    fits = '"the claim is closed\n' + one_more_line * (MAX_LINES - 2) + 'at last"'
    too_long = '"the claim is closed\n' + one_more_line * (MAX_LINES - 1) + 'at last"'

    assert [quote.artifact for quote in extract_quotes(fits)] == [""]
    assert extract_quotes(too_long) == [
        Quote(1, '"the claim is closed', UNPAIRED_MARK),
        Quote(MAX_LINES + 1, '"', UNPAIRED_MARK),
    ]


def test_a_mark_glued_to_a_word_or_a_number_does_not_open_a_quotation():
    # An inch sign. The quotation on the next line is read as it was before.
    document = (
        'The office has a 5" tablet, and the annex says that\n'
        'it is listed as "office equipment under the annex" there.'
    )
    assert extract_quotes(document) == [
        Quote(1, '" tablet, and the annex says that', UNPAIRED_MARK),
        Quote(2, "office equipment under the annex"),
    ]


def test_a_quotation_may_open_right_after_a_bracket_and_go_on():
    document = (
        'The note is short ("the claim is closed once payroll\n'
        'confirms that the payment was made") and says no more.'
    )
    assert extract_quotes(document) == [Quote(1, CLOSED_ONCE_PAID)]


def test_a_line_with_more_than_one_lone_mark_opens_no_quotation():
    # A closing mark with no partner, then an opening one. Reading on from
    # the second would drop the first without a word.
    document = (
        f"He wrote{CLOSE} and then {OPEN}the claim is closed once payroll\n"
        f"confirms that the payment was made{CLOSE} and no more."
    )
    assert extract_quotes(document) == [
        Quote(1, f"{CLOSE} and then {OPEN}the claim is closed once payroll", UNPAIRED_MARK),
        Quote(2, f"{CLOSE} and no more.", UNPAIRED_MARK),
    ]


def test_a_curly_quotation_that_holds_straight_marks_does_not_go_on():
    # A known limit. On one line the curly pair holds the straight marks. Left
    # open, it is not joined: the pair inside is read alone, and the curly
    # marks are listed on both lines.
    document = (
        f'He wrote {OPEN}the claim and "the receipt must be itemized by the supplier" too,\n'
        f"and then no more{CLOSE} at all."
    )
    assert extract_quotes(document) == [
        Quote(1, "the receipt must be itemized by the supplier"),
        Quote(1, f'{OPEN}the claim and "the receipt must be itemized by the supplier" too,', UNPAIRED_MARK),
        Quote(2, f"{CLOSE} at all.", UNPAIRED_MARK),
    ]


def test_two_marks_glued_to_numbers_on_two_lines_do_not_make_a_quotation():
    document = 'One desk has a 5" tablet and\nthe other one has a 7" tablet.'
    assert [quote.artifact for quote in extract_quotes(document)] == [UNPAIRED_MARK, UNPAIRED_MARK]


def test_a_mark_that_opens_the_next_quotation_does_not_close_the_one_left_open():
    # The first quotation never closes. The second one is still read.
    document = (
        'The note says "the claim is closed once payroll\n'
        'confirms it, and "the receipt must be itemized by the supplier" too.'
    )
    assert extract_quotes(document) == [
        Quote(1, '"the claim is closed once payroll', UNPAIRED_MARK),
        Quote(2, "the receipt must be itemized by the supplier"),
    ]


def test_a_curly_mark_left_open_does_not_go_past_another_opening_mark():
    document = (
        f"It says {OPEN}the claim is closed once payroll\n"
        f"confirms it, and {OPEN}the receipt must be itemized by the supplier{CLOSE} too."
    )
    assert extract_quotes(document) == [
        Quote(1, f"{OPEN}the claim is closed once payroll", UNPAIRED_MARK),
        Quote(2, "the receipt must be itemized by the supplier"),
    ]


def test_emphasis_marks_around_a_quotation_do_not_keep_it_from_going_on():
    document = (
        'The note says *"the claim is closed once payroll\n'
        'confirms that the payment was made"*, and the annex adds that **"the receipt must be\n'
        'itemized by the supplier"** for every claim.'
    )
    assert extract_quotes(document) == [
        Quote(1, CLOSED_ONCE_PAID),
        Quote(2, "the receipt must be itemized by the supplier"),
    ]


def test_text_between_two_quotations_is_set_aside_with_the_emphasis_marks_around_it():
    line = 'A 5" tablet is listed as *"office equipment under the annex"*, not as _"a tool of the trade"_ here.'
    assert extract_quotes(line) == [
        Quote(1, "tablet is listed as *", BETWEEN_QUOTATIONS),
        Quote(1, "*, not as _", BETWEEN_QUOTATIONS),
        Quote(1, '"_ here.', UNPAIRED_MARK),
    ]


def test_a_quoted_emphasis_mark_is_still_a_quotation():
    assert extract_quotes('Type "*" for any name, and "**" for any folder.') == [Quote(1, "*"), Quote(1, "**")]


def test_a_real_quotation_in_emphasis_is_not_set_aside():
    line = 'He wrote "*the claim is closed once payroll confirms that the payment was made*" in the memo.'
    assert extract_quotes(line) == [Quote(1, f"*{CLOSED_ONCE_PAID}*")]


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
