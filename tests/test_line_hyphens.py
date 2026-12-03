"""A word divided by a hyphen at the end of a line of the source.

Text converted from a PDF breaks words to fit the line: "fork-" ends one line
and "lift" opens the next. Nothing tells that hyphen from the one of
"high-visibility" broken at the same place, so a quotation may write it or not.
"""

import itertools
import random
import time

import pytest

from citation_verifier import Source, check_document
from citation_verifier.normalize import normalize, normalize_source, normalize_with_joins
from citation_verifier.verify import FAIL, OK

MANUAL = Source.from_text(
    "manual.txt",
    """
Everyone on the loading floor wears safety shoes and a high-
visibility vest. Only staff with a valid licence may drive a fork-
lift truck, and the licence is renewed after a practical re-
assessment every two years.

A truck that fails the daily check is taken out of ser-

Loading floor manual - page 2

vice until the workshop has signed it off.
""",
)


def judge(quoted, source=MANUAL):
    [result] = check_document(f'The summary says "{quoted}" about it.', [source])
    return result


@pytest.mark.parametrize(
    "quoted",
    [
        pytest.param("Only staff with a valid licence may drive a forklift truck", id="word-divided-to-fit-the-line"),
        pytest.param("Only staff with a valid licence may drive a fork-lift truck", id="same-word-with-the-hyphen"),
        pytest.param("wears safety shoes and a high-visibility vest", id="hyphen-that-belongs-to-the-word"),
        pytest.param("wears safety shoes and a highvisibility vest", id="same-word-without-the-hyphen"),
        pytest.param(
            "wears safety shoes and a high-visibility vest. Only staff with a valid licence may drive a "
            "forklift truck, and the licence is renewed after a practical re-assessment every two years.",
            id="three-line-ends-each-read-its-own-way",
        ),
    ],
)
def test_a_quotation_may_write_the_hyphen_of_a_line_end_or_leave_it_out(quoted):
    assert judge(quoted).status == OK


def test_fragments_that_need_different_readings_are_still_in_one_source_in_order():
    result = judge(
        "wears safety shoes and a high-visibility vest ... may drive a forklift truck, and the licence is renewed"
    )
    assert (result.status, result.fragments_checked) == (OK, 2)


@pytest.mark.parametrize(
    "quoted",
    [
        pytest.param("Only staff with a valid licence may drive a fork", id="ends-inside-the-divided-word"),
        pytest.param("lift truck, and the licence is renewed after", id="begins-inside-the-divided-word"),
        pytest.param("Only staff with a valid licence may drive a fork lift truck", id="written-as-two-words"),
        pytest.param("Only staff with a valid licence may drive a fork--lift truck", id="two-hyphens-for-one"),
        pytest.param("Only staff with a valid licence may drive a forklift-truck", id="hyphen-somewhere-else"),
    ],
)
def test_the_divided_word_is_still_one_word(quoted):
    assert judge(quoted).status == FAIL


def test_the_closest_passage_shows_the_divided_word_in_one_piece():
    result = judge("Only staff with a valid licence may drive a fork")
    assert result.closest.text == "only staff with a valid licence may drive a forklift"
    assert result.closest.inside_word


def test_a_page_footer_between_the_two_halves_is_not_bridged():
    # The hyphen is followed by an empty line, so nothing says where the word goes on.
    assert judge("A truck that fails the daily check is taken out of service until").status == FAIL


@pytest.mark.parametrize(
    ("raw", "text", "places"),
    [
        pytest.param("drive a fork-\nlift truck", "drive a forklift truck", [12], id="plain"),
        pytest.param("drive a fork- \r\n   lift truck", "drive a forklift truck", [12], id="spaces-around-the-break"),
        pytest.param("drive a fork\N{HYPHEN}\nlift truck", "drive a forklift truck", [12], id="typographic-hyphen"),
        pytest.param("a re-\nassess-\nment", "a reassessment", [4, 10], id="two-in-one-word"),
        pytest.param("state-of-\nthe-art", "state-ofthe-art", [8], id="next-to-hyphens-that-stay"),
        pytest.param("Stra\N{LATIN SMALL LETTER SHARP S}en-\nbahn", "strassenbahn", [8], id="letter-that-grows"),
    ],
)
def test_the_hyphen_leaves_the_text_and_its_place_is_kept(raw, text, places):
    assert normalize_source(raw) == (text, normalize_with_joins(raw)[1], frozenset(places))
    assert normalize(raw) == text


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        pytest.param("the end of a para-\n\ngraph", "the end of a para-graph", id="empty-line-after-it"),
        pytest.param("items:\n- first\n- second", "items-first-second", id="list-markers"),
        pytest.param("charged -\nnot shared", "charged-not shared", id="space-before-it"),
        pytest.param("charged \N{EM DASH}\nnot shared", "charged-not shared", id="dash"),
        pytest.param("pages 10-\n20 of the file", "pages 10-20 of the file", id="between-numbers"),
        pytest.param("a 10-\nday notice", "a 10-day notice", id="after-a-digit"),
    ],
)
def test_other_hyphens_at_a_line_end_are_read_as_before(raw, text):
    assert normalize_source(raw) == (text, frozenset(), frozenset())


def test_a_private_use_character_never_passes_for_a_line_hyphen():
    assert normalize_source(f"fork{chr(0xE003)}lift") == ("fork lift", frozenset(), frozenset())


def _word(draw):
    letters = "".join(draw.choice("ab\N{LATIN SMALL LETTER E WITH ACUTE}\N{LATIN SMALL LETTER SHARP S}")
                      for _ in range(draw.randint(1, 3)))
    if draw.random() < 0.3:
        letters += "-" + draw.choice("ab")
    return letters


def test_the_search_agrees_with_reading_the_source_every_possible_way():
    # The search answers at once for every way of reading the hyphens that end
    # a line. Here each reading is written out and searched as plain text, by
    # the code that was there before, and the two answers are compared.
    draw = random.Random(11)
    compared = found = across = 0
    for _ in range(800):
        words = [_word(draw) for _ in range(draw.randint(2, 7))]
        gaps = [draw.choice([" ", "-\n", "-\n", " - ", "\n", "-"]) for _ in words[1:]]
        raw = words[0] + "".join(gap + word for gap, word in zip(gaps, words[1:]))
        source = Source.from_text("source.txt", raw)
        choices = [("-", "") if gap == "-\n" else (gap,) for gap in gaps]
        readings = [
            Source.from_text("reading.txt", words[0] + "".join(g + w for g, w in zip(reading, words[1:])))
            for reading in itertools.product(*choices)
        ]
        assert all(not reading.line_hyphens for reading in readings)

        for _ in range(12):
            text = draw.choice(readings).text
            if draw.random() < 0.6:  # whole words, which is what can be found
                pieces = text.split(" ")
                low = draw.randrange(len(pieces))
                fragment = " ".join(pieces[low:draw.randint(low + 1, len(pieces))])
            else:
                low = draw.randrange(len(text))
                fragment = text[low:draw.randint(low + 1, len(text))]
            if draw.random() < 0.3:
                cut = draw.randint(0, len(fragment))
                fragment = fragment[:cut] + "-" + fragment[cut:]
            fragment = normalize(fragment)
            if not fragment:
                continue
            expected = any(reading.find(fragment) >= 0 for reading in readings)
            span = source.find_span(fragment)
            assert (span is not None) == expected, (raw, fragment)
            compared += 1
            if span is not None:
                found += 1
                across += source.text.find(fragment) < 0
                begin, end = span
                assert source.text[begin:end].replace("-", "") == fragment.replace("-", ""), (raw, fragment)
                assert source.find(fragment) == begin
                assert source.find_span(fragment, begin) == span
                later = source.find_span(fragment, begin + 1)
                assert later is None or later[0] > begin
    # Each answer has to come up often, or the comparison proves little: found,
    # not found, and found only because a line ended in a hyphen.
    assert (compared - found > 1000, found > 1000, across > 200) == (True, True, True), (compared, found, across)


def test_many_line_ends_do_not_slow_the_search_down():
    lines = [
        f"the pallet in bay {number} is checked by a fork-\nlift driver every morn-\ning"
        for number in range(20_000)
    ]
    source = Source.from_text("log.txt", "\n".join(lines))
    started = time.perf_counter()
    for number in range(0, 20_000, 100):
        assert source.find(normalize(f"bay {number} is checked by a fork-lift driver every morning")) >= 0
    assert source.find(normalize("bay 20000 is checked by a fork-lift driver every morning")) == -1
    assert time.perf_counter() - started < 5
