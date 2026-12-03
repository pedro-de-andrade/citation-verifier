"""The closest passage shown next to a failure, and its score."""

from citation_verifier.closest import _similarity, closest_passage
from citation_verifier.normalize import normalize
from citation_verifier.sources import Source

HANDBOOK = Source.from_text(
    "handbook.md",
    """
    The reading room opens at nine and closes at six on weekdays. Members may borrow up to
    six items at a time, and each loan lasts twenty-one days. A loan can be renewed twice
    unless another member has reserved the item. Late returns pause the card until the
    item is back.
    """,
)


def closest_to(quoted, *sources):
    return closest_passage(normalize(quoted), sources or (HANDBOOK,))


def test_a_changed_word_points_to_the_passage_it_was_taken_from():
    closest = closest_to("Members may borrow up to ten items at a time, and each loan lasts twenty-one days")
    assert closest.source == "handbook.md"
    assert closest.text == "members may borrow up to six items at a time and each loan lasts twenty-one days"
    assert closest.score == 0.96


def test_a_change_at_the_edge_is_shown_next_to_what_it_replaced():
    closest = closest_to("Guests may borrow up to six items at a time, and each loan lasts twenty-one days")
    assert closest.text == "members may borrow up to six items at a time and each loan lasts twenty-one days"


def test_a_dropped_word_is_visible_in_the_closest_passage():
    closest = closest_to("A loan can be renewed unless another member has reserved the item")
    assert closest.text == "a loan can be renewed twice unless another member has reserved the item"


def test_no_shared_run_of_three_words_means_no_candidate():
    assert closest_to("Every visitor receives a printed map of the building at the entrance") is None


def test_a_fragment_of_fewer_than_three_words_has_no_candidate():
    assert closest_to("extraordinarily-long-hyphenated-term another-such-term") is None


def test_the_better_of_two_sources_wins_and_a_tie_goes_to_the_first_declared():
    weaker = Source.from_text("notice.md", "Members may borrow up to two games at once.")
    twin = Source(name="copy.md", text=HANDBOOK.text)
    quoted = "Members may borrow up to ten items at a time, and each loan lasts twenty-one days"

    assert closest_to(quoted, weaker, HANDBOOK).source == "handbook.md"
    assert closest_to(quoted, HANDBOOK, twin).source == "handbook.md"
    assert closest_to(quoted, twin, HANDBOOK).source == "copy.md"


def test_a_chance_match_with_as_many_votes_does_not_hide_the_real_passage():
    # Both sentences share the opening runs with the quotation, so they tie on
    # votes and the first one would win on position alone.
    notice = Source.from_text(
        "notice.md",
        "Late returns pause the card for a week. Late returns pause the loan until the fine is paid.",
    )
    closest = closest_to("Late returns pause the loans until the fines are paid", notice)
    assert closest.text == "late returns pause the loan until the fine is paid"


def test_the_passage_with_most_runs_in_common_is_compared_however_often_one_run_repeats():
    # Seven sentences open like the quotation, and only a few of the places
    # that got votes are compared. The count of votes has to put the passage
    # the quotation was taken from among them.
    notice = Source.from_text(
        "notice.md",
        """
        The fee is waived when the item was returned to another branch on time. The fee is
        waived for students. The fee is waived for retired members. The fee is waived for
        volunteers. The fee is waived for staff. The fee is waived for children. The fee is
        waived for guests of the library.
        """,
    )
    closest = closest_to("The fee is waived when the item was returned to another branch too late", notice)
    assert closest.text == "the fee is waived when the item was returned to another branch on time"


def test_a_quotation_that_agrees_with_the_source_only_at_its_end_is_lined_up_from_there():
    # The shared words are the last ten of the quotation. Each run of them
    # says where the quotation would begin: that many words earlier.
    closest = closest_to(
        "Members who keep a book past its date lose the right to borrow for a month, "
        "and late returns pause the card until the item is back"
    )
    assert closest.source == "handbook.md"
    assert closest.text.endswith("late returns pause the card until the item is back")


def test_the_last_words_of_a_source_are_looked_at_too():
    # The only run of three words that the two share is the one that ends the source.
    closest = closest_to("Every unpaid fine stays on record until that item is back")
    assert closest.text.endswith("until the item is back")


def test_the_score_of_a_long_passage_counts_every_character():
    # From 200 characters on, the comparison of the standard library leaves the
    # commonest characters out unless it is told not to, and the score of a
    # passage like this one comes out much lower than the two texts deserve.
    fragment = HANDBOOK.text.replace("each loan lasts twenty-one days", "every loan ends after a fortnight")
    assert len(fragment) > 200
    closest = closest_passage(fragment, [HANDBOOK])
    assert closest.text == HANDBOOK.text
    assert closest.score == 0.92


def test_the_score_is_rounded_down_so_only_an_identical_passage_could_reach_one():
    fragment = HANDBOOK.text.replace("renewed twice", "renewed thrice")
    closest = closest_passage(fragment, [HANDBOOK])
    assert closest.text == HANDBOOK.text
    assert closest.score == 0.99


def test_the_score_is_exact_to_the_hundredth():
    # 29 characters in common out of 50 on each side is 0.58. Rounding down
    # through floating point used to print 0.57.
    assert _similarity("x" * 29 + "a" * 21, "x" * 29 + "b" * 21) == 0.58
