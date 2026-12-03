"""Words that whoever quotes adds in square brackets.

"They [the drivers] would use a shuttle" is a fair quotation of "they would
use a shuttle" when the source is talking about drivers there. The brackets
can add to a passage. They can never stand for words of the source, and what
they hold has to come from the same place of the source.

A quotation that passes this way is "bracketed", not "ok": the added words
were set aside, not compared, and the result carries them for a reviewer.
"""

import time

import pytest

from citation_verifier import Source, check_document
from citation_verifier.extract import split_added_words
from citation_verifier.verify import BRACKETED, FAIL, NEARBY, OK, STITCHED

SURVEY = Source.from_text(
    "survey.md",
    """
Drivers were asked what would make them leave the car at home. In the last
survey, 30% of drivers said they would use a shuttle if it ran before seven.
Cyclists asked for covered racks next to the main entrance.

The overtime report runs every Monday. The alert does not block the schedule:
it is shown to the manager, who decides whether the shift goes ahead.
""",
)


def judge(quoted, sources=(SURVEY,)):
    [result] = check_document(f'The summary says "{quoted}" about it.', list(sources))
    return result


@pytest.mark.parametrize(
    ("quoted", "set_aside"),
    [
        pytest.param(
            "30% of drivers said they [the drivers] would use a shuttle", ("the drivers",), id="who-they-are"
        ),
        pytest.param("The [overtime] alert does not block the schedule", ("overtime",), id="which-alert"),
        pytest.param(
            "[T]hey [the drivers] would use a shuttle if it ran before seven",
            ("the drivers",),
            id="next-to-a-capital-changed-in-brackets",
        ),
        pytest.param(
            "30% of drivers said they [the drivers] would use a shuttle ... The [overtime] alert does not "
            "block the schedule",
            ("the drivers", "overtime"),
            id="in-each-fragment",
        ),
        pytest.param(
            "30% of DRIVERS said they [ the  Drivers ] would use a shuttle",
            ("the Drivers",),
            id="as-written-with-single-spaces",
        ),
    ],
)
def test_added_words_that_the_source_uses_nearby_are_set_aside(quoted, set_aside):
    result = judge(quoted)
    assert (result.status, result.found_in, result.text) == (BRACKETED, ("survey.md",), quoted)
    assert result.set_aside == set_aside


def test_every_pair_of_brackets_is_listed_once_the_quotation_is_read_without_them():
    # "shuttle" stands where the source has it, but the quotation passed without any of its brackets.
    result = judge("30% of drivers said they [the drivers] would use a [shuttle]")
    assert (result.status, result.set_aside) == (BRACKETED, ("the drivers", "shuttle"))


def test_brackets_around_words_the_source_has_in_that_place_change_nothing():
    # Nothing has to be set aside: with or without the brackets, these are the words of the source.
    result = judge("[In the last survey] 30% of drivers said they would use a shuttle")
    assert (result.status, result.set_aside) == (OK, ())


@pytest.mark.parametrize(
    "quoted",
    [
        pytest.param("The [fire] alert does not block the schedule", id="word-the-source-never-uses"),
        pytest.param("30% of drivers said they would [not] use a shuttle", id="short-word-that-turns-it-around"),
        pytest.param("30% of drivers said they [7 of them] would use a shuttle", id="number"),
        pytest.param("30% of cyclists said they [the drivers] would use a shuttle", id="word-changed-outside"),
        pytest.param("30% of drivers [and cyclists] would use a shuttle if it ran", id="brackets-in-place-of-words"),
        pytest.param(
            "The alert does not block the schedule ... 30% of drivers said they [the drivers] would use a shuttle",
            id="fragments-in-another-order",
        ),
        pytest.param("they [the drivers] would use a shuttle", id="too-short-without-the-added-words"),
    ],
)
def test_other_brackets_do_not_excuse_a_quotation(quoted):
    result = judge(quoted)
    assert (result.status, result.set_aside) == (FAIL, ())


def test_a_failure_still_shows_the_quotation_with_its_brackets():
    result = judge("The [fire] alert does not block the schedule")
    assert result.not_found == "the fire alert does not block the schedule"
    assert result.closest.text == "the alert does not block the schedule"


def test_nearby_is_a_distance_from_the_passage():
    quoted = "The alert does not block the schedule [for cyclists]"
    opening = "Cyclists asked for covered racks."
    passage = "The alert does not block the schedule."
    between = "The reading room opens at nine. " * 12
    assert NEARBY < len(between) < 2 * NEARBY

    close_by = Source.from_text("short.md", f"{opening} {passage}")
    too_far = Source.from_text("long.md", f"{opening} {between}{passage}")
    after = Source.from_text("after.md", f"{passage} {opening}")

    assert judge(quoted, [close_by]).status == BRACKETED
    assert judge(quoted, [after]).status == BRACKETED
    assert judge(quoted, [too_far]).status == FAIL


# Next to an omission mark. The source says "it" in the passage that is quoted, and
# names the shuttle in another sentence.
LEAVES = "From Monday it leaves the north gate every twenty minutes between six and nine."
NAMES_IT = "The shuttle takes eleven minutes to reach the station."
NAMED_AFTER = Source.from_text("timetable.md", f"{LEAVES} {NAMES_IT}")
ADDED_AND_OMITTED = "[The shuttle] ... leaves the north gate every twenty minutes"


@pytest.mark.parametrize(
    "quoted",
    [
        pytest.param(ADDED_AND_OMITTED, id="with-an-omission-mark-after-it"),
        pytest.param(ADDED_AND_OMITTED.replace(" ...", ""), id="with-nothing-after-it"),
    ],
)
def test_an_added_word_is_set_aside_with_or_without_an_omission_mark_after_it(quoted):
    # Read as text, "[The shuttle] ..." is a fragment of its own, which the source has
    # only after the passage: every fragment is there, in another order.
    result = judge(quoted, [NAMED_AFTER])
    assert (result.status, result.found_in) == (BRACKETED, ("timetable.md",))
    assert (result.set_aside, result.fragments_checked) == (("The shuttle",), 1)


def test_an_added_word_next_to_an_omission_mark_still_has_to_be_nearby():
    between = "The reading room opens at nine. " * 12
    assert NEARBY < len(between)
    too_far = [Source.from_text("long.md", f"{LEAVES} {between}{NAMES_IT}")]
    in_another_source = [Source.from_text("short.md", LEAVES), Source.from_text("notice.md", NAMES_IT)]
    never_named = [Source.from_text("short.md", LEAVES)]

    result = judge(ADDED_AND_OMITTED, too_far)
    assert (result.status, result.found_in, result.set_aside) == (STITCHED, ("long.md",), ())
    result = judge(ADDED_AND_OMITTED, in_another_source)
    assert (result.status, result.found_in, result.set_aside) == (STITCHED, ("notice.md", "short.md"), ())
    result = judge(ADDED_AND_OMITTED, never_named)
    assert (result.status, result.not_found, result.set_aside) == (FAIL, "the shuttle", ())
    # With nothing after them, the same brackets fail in all three.
    for sources in (too_far, in_another_source, never_named):
        assert judge(ADDED_AND_OMITTED.replace(" ...", ""), sources).status == FAIL


def test_a_short_word_next_to_an_omission_mark_is_never_set_aside():
    # "[Not]" is no clarification, however near the source uses the word.
    source = Source.from_text("timetable.md", f"{LEAVES} It does not stop at the south gate.")
    result = judge(ADDED_AND_OMITTED.replace("The shuttle", "Not"), [source])
    assert (result.status, result.set_aside) == (STITCHED, ())


def test_added_words_do_not_excuse_fragments_that_are_stitched_without_them():
    notice = Source.from_text("notice.md", "Cyclists asked for covered racks next to the main entrance.")

    # Without the added words the two fragments are still in another order.
    result = judge(
        "[The shuttle] ... takes eleven minutes to reach the station ... it leaves the north gate every twenty minutes",
        [NAMED_AFTER],
    )
    assert (result.status, result.found_in, result.set_aside) == (STITCHED, ("timetable.md",), ())
    # And here they are still in two sources.
    result = judge(f"{ADDED_AND_OMITTED} ... covered racks next to the main entrance", [NAMED_AFTER, notice])
    assert (result.status, result.found_in, result.set_aside) == (STITCHED, ("timetable.md", "notice.md"), ())


def test_an_added_word_the_source_has_before_the_passage_is_read_as_a_fragment():
    # Nothing has to be set aside: the source has "the shuttle", and the passage after it.
    # A fragment is found at any distance, so this one does not have to be nearby.
    between = "The reading room opens at nine. " * 12
    assert NEARBY < len(between)
    for source in (f"{NAMES_IT} {LEAVES}", f"{NAMES_IT} {between}{LEAVES}"):
        result = judge(ADDED_AND_OMITTED, [Source.from_text("timetable.md", source)])
        assert (result.status, result.set_aside, result.fragments_checked) == (OK, (), 2)


@pytest.mark.parametrize(
    "quoted",
    [
        pytest.param(ADDED_AND_OMITTED.replace("The shuttle", "Never"), id="with-an-omission-mark-after-it"),
        pytest.param(ADDED_AND_OMITTED.replace("The shuttle] ...", "Never]"), id="with-nothing-after-it"),
    ],
)
def test_what_an_added_word_does_to_the_sentence_is_left_to_the_reviewer(quoted):
    # A known limit: "never" turns the passage around, and the source uses the word nearby.
    # The quotation is listed with the word, which is all the tool can say about it.
    source = Source.from_text("timetable.md", f"{LEAVES} It never stops at the south gate.")
    result = judge(quoted, [source])
    assert (result.status, result.set_aside) == (BRACKETED, ("Never",))


def test_a_source_that_uses_the_added_word_is_preferred_to_one_that_does_not():
    other = Source.from_text(
        "notice.md", "As of May, 30% of drivers said they would use a shuttle if it ran before seven."
    )
    result = judge("In the last survey, 30% of drivers said they [the drivers] would use a shuttle", [other, SURVEY])
    assert (result.status, result.found_in) == (BRACKETED, ("survey.md",))
    result = judge("30% of drivers said they [the cyclists] would use a shuttle", [other, SURVEY])
    assert (result.status, result.found_in) == (BRACKETED, ("survey.md",))
    assert judge("30% of drivers said they [the cyclists] would use a shuttle", [other]).status == FAIL


def test_brackets_that_the_source_has_are_compared_as_text():
    source = Source.from_text("minutes.md", "The chair said they [the drivers] would use a shuttle if it ran early.")
    result = judge("they [the drivers] would use a shuttle if it ran early", [source])
    assert (result.status, result.set_aside) == (OK, ())
    assert judge("they [the cyclists] would use a shuttle if it ran early", [source]).status == FAIL


@pytest.mark.parametrize(
    ("text", "bare", "added"),
    [
        pytest.param("they [the Drivers] would", "they   would", ["the Drivers"], id="words"),
        pytest.param("the [overtime] alert [of Monday]", "the   alert  ", ["overtime", "of Monday"], id="two-pairs"),
        pytest.param("the [  overtime \t alert ] rule", "the   rule", ["overtime alert"], id="spaces-inside"),
        pytest.param("the reciept [sic] is required", "the reciept [sic] is required", [], id="sic"),
        pytest.param("paid [...] in full [\N{HORIZONTAL ELLIPSIS}] today", None, [], id="omission-marks"),
        pytest.param("[T]he alert", "[T]he alert", [], id="capital-changed"),
        pytest.param("said they [7 of them] would", "said they [7 of them] would", [], id="with-a-number"),
        pytest.param("decision [12] of the board", "decision [12] of the board", [], id="number-alone"),
        pytest.param("an open [bracket and no end", "an open [bracket and no end", [], id="never-closed"),
    ],
)
def test_only_words_in_square_brackets_are_taken_out(text, bare, added):
    assert split_added_words(text) == (text if bare is None else bare, added)


def test_a_line_full_of_opening_brackets_is_read_once():
    text = "[some words and no closing bracket " * 50_000
    started = time.perf_counter()
    assert split_added_words(text) == (text, [])
    assert time.perf_counter() - started < 5
