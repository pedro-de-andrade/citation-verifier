"""What normalization ignores, and what it must keep visible.

Special characters are written by name: several are invisible, and the point of
each case is exactly which character it holds.
"""

import time

import pytest

from citation_verifier.normalize import normalize, normalize_with_joins

APOSTROPHE = "\N{RIGHT SINGLE QUOTATION MARK}"
OPEN, CLOSE = "\N{LEFT DOUBLE QUOTATION MARK}", "\N{RIGHT DOUBLE QUOTATION MARK}"


@pytest.mark.parametrize(
    ("variant", "plain"),
    [
        pytest.param("Solicitação de reembolso até amanhã", "solicitacao de reembolso ate amanha", id="accents"),
        pytest.param("  The   CLAIM\n is\tPaid ", "the claim is paid", id="case-and-whitespace"),
        pytest.param(
            f"the employee{APOSTROPHE}s {OPEN}own{CLOSE} claim",
            "the employee s own claim",
            id="typographic-quotes",
        ),
        pytest.param("**written** *approval* and `code`", "written approval and code", id="emphasis-marks"),
        pytest.param("_emphasis_ on due_date and __strong__", "emphasis on due_date and strong", id="underscores"),
        pytest.param(
            "re\N{SOFT HYPHEN}im\N{ZERO WIDTH SPACE}bursed\N{ZERO WIDTH NO-BREAK SPACE} in full",
            "reimbursed in full",
            id="invisible-characters",
        ),
        pytest.param("the reciept (sic) is required [SIC] today", "the reciept is required today", id="sic"),
        pytest.param(
            "the reciept [*sic*] is required (_sic_) today", "the reciept is required today", id="sic-in-emphasis"
        ),
        pytest.param("Paid: yes; (approved), [final]!", "paid yes approved final", id="punctuation"),
        pytest.param("Lodging | 180 euros | per night", "lodging 180 euros per night", id="table-bars"),
        pytest.param(
            "the \N{LATIN SMALL LIGATURE FI}nance team has 30\N{NO-BREAK SPACE}days",
            "the finance team has 30 days",
            id="ligature-and-no-break-space",
        ),
        pytest.param("wait\N{HORIZONTAL ELLIPSIS} then pay", "wait then pay", id="one-character-ellipsis"),
        pytest.param(
            "\N{INVERTED QUESTION MARK}Paid\N{DOUBLE LOW-9 QUOTATION MARK}yes\N{SINGLE LOW-9 QUOTATION MARK}no",
            "paid yes no",
            id="inverted-and-low-marks",
        ),
        pytest.param(
            "Acme Books\N{TRADE MARK SIGN} and Acme Pay\N{REGISTERED SIGN} are licensed",
            "acme books and acme pay are licensed",
            id="trademark-signs",
        ),
        pytest.param(
            'See the [cost estimate](annexes/estimate.md) and the [forms](#forms "All forms").',
            "see the cost estimate and the forms",
            id="link-address",
        ),
        pytest.param(
            "![floor plan](img/plan.png) and [notes](https://example.org/wiki/Loan_(library))",
            "floor plan and notes",
            id="image-and-address-with-brackets",
        ),
        pytest.param(
            "held for five days[^1] and then released.[^desk]\n\n[^1]: Counted from the notice.",
            "held for five days and then released counted from the notice",
            id="footnote-marks",
        ),
        pytest.param(
            "renewed twice, ~~or three times,~~ unless reserved, for ~~14~~21 days",
            "renewed twice unless reserved for 21 days",
            id="struck-text",
        ),
        pytest.param(
            "- Late returns pause the card \N{EM DASH}",
            "late returns pause the card",
            id="dashes-at-the-edges",
        ),
        pytest.param(
            "\N{EN DASH} most answers, about 70% --", "most answers about 70%", id="other-dashes-at-the-edges"
        ),
        pytest.param(
            "[T]he heaviest items go at the bottom, and [é]cole stays",
            "the heaviest items go at the bottom and ecole stays",
            id="letter-changed-in-brackets",
        ),
    ],
)
def test_formatting_differences_disappear(variant, plain):
    assert normalize(variant) == plain


@pytest.mark.parametrize(
    "written",
    [
        pytest.param("above 10000 euros", id="no-mark"),
        pytest.param("above 10,000 euros", id="comma"),
        pytest.param("above 10.000 euros", id="point"),
        pytest.param("above 10 000 euros", id="space"),
        pytest.param("above 10\N{NO-BREAK SPACE}000 euros", id="no-break-space"),
        pytest.param("above 10\N{NARROW NO-BREAK SPACE}000 euros", id="narrow-no-break-space"),
    ],
)
def test_a_number_compares_equal_however_its_thousands_are_set_apart(written):
    assert normalize(written) == "above 10 000 euros"


@pytest.mark.parametrize(
    ("spaced", "tight"),
    [
        pytest.param("acima de R$ 50.000,00 por mês", "acima de R$50.000,00 por mês", id="real"),
        pytest.param("a fee of US$ 250 per seat", "a fee of US$250 per seat", id="dollar-after-letters"),
        pytest.param(
            "up to \N{EURO SIGN}\N{NO-BREAK SPACE}5 a day", "up to \N{EURO SIGN}5 a day", id="euro-no-break-space"
        ),
        pytest.param("a deposit of \N{POUND SIGN}\t20", "a deposit of \N{POUND SIGN}20", id="pound-and-a-tab"),
        pytest.param("a fine of **$** 12", "a fine of $12", id="sign-in-emphasis"),
        pytest.param("a fine of \N{FULLWIDTH DOLLAR SIGN} 12", "a fine of $12", id="full-width-sign"),
    ],
)
def test_the_space_after_a_currency_sign_is_not_compared(spaced, tight):
    assert normalize(spaced) == normalize(tight)


@pytest.mark.parametrize(
    ("written", "compared"),
    [
        pytest.param("1240 answers", "1 240 answers", id="four-digits"),
        # Six and nine digits: no digit is left over to stand alone at the front.
        pytest.param("a stock of 250000 units", "a stock of 250 000 units", id="six-digits"),
        pytest.param("a budget of 1234567", "a budget of 1 234 567", id="seven-digits"),
        pytest.param("record 123456789 of the file", "record 123 456 789 of the file", id="nine-digits"),
        pytest.param("in 2024", "in 2 024", id="year"),
        pytest.param("up to 999 items", "up to 999 items", id="three-digits-stay"),
        pytest.param("code AB12345", "code ab12 345", id="digits-after-letters"),
        pytest.param("pi is 3.14159", "pi is 3 14 159", id="digits-after-a-decimal-point"),
        pytest.param("on 10/12/2026", "on 10/12/2 026", id="year-in-a-date"),
    ],
)
def test_a_long_run_of_digits_is_compared_in_groups_of_three(written, compared):
    text, joins = normalize_with_joins(written)
    assert text == compared
    # Each space put inside the number is a join, so a quotation may not cut there.
    between_digits = [
        index
        for index in range(1, len(text) - 1)
        if text[index] == " " and text[index - 1].isdigit() and text[index + 1].isdigit()
    ]
    assert set(between_digits) <= joins


@pytest.mark.parametrize(
    "dash",
    [
        pytest.param(" \N{EM DASH} ", id="spaced-em-dash"),
        pytest.param("\N{EM DASH}", id="em-dash"),
        pytest.param(" \N{EN DASH} ", id="spaced-en-dash"),
        pytest.param(" - ", id="spaced-hyphen"),
        pytest.param("-", id="hyphen"),
        pytest.param(" \N{MINUS SIGN} ", id="minus-sign"),
        pytest.param("\N{NON-BREAKING HYPHEN}", id="non-breaking-hyphen"),
        pytest.param("  -\n", id="hyphen-at-a-line-break"),
    ],
)
def test_every_dash_and_its_spacing_compare_equal(dash):
    assert normalize(f"charged{dash}not shared") == "charged-not shared"


@pytest.mark.parametrize(
    ("quoted", "source"),
    [
        pytest.param("within 60 days", "within 30 days", id="number"),
        pytest.param("10 of the cost", "10% of the cost", id="percent-sign"),
        pytest.param("approved by the director", "approved by the manager", id="word"),
        pytest.param("the claim is paid", "the claims are paid", id="singular-plural"),
        pytest.param("net and gross", "net/gross", id="slash"),
        pytest.param("due date", "due_date", id="identifier"),
        pytest.param("clause 4[b](ii) applies", "clause 4[b](iii) applies", id="brackets-that-are-not-a-link"),
        pytest.param("handlers[event](payload)", "handlers[event](request)", id="index-and-call"),
        pytest.param("the [annex](page 12) applies", "the [annex](page 14) applies", id="round-brackets-with-a-space"),
        pytest.param("as decision [12] says", "as decision [13] says", id="number-in-brackets-without-a-caret"),
        pytest.param("lasts ~~ 14 ~~ days", "lasts days", id="tildes-set-apart-from-the-text"),
        pytest.param("a wait of ~5 days", "a wait of 5 days", id="one-tilde"),
        pytest.param("-5 degrees or lower", "5 degrees or lower", id="minus-sign-before-a-number"),
        pytest.param("\N{MINUS SIGN}5 degrees or lower", "5 degrees or lower", id="typographic-minus-sign"),
        pytest.param("-R$ 50,00 no mês", "R$ 50,00 no mês", id="minus-sign-before-an-amount"),
        pytest.param("-US$250 per seat", "US$250 per seat", id="minus-sign-before-a-currency-code"),
        pytest.param("a balance of 1.200,00-", "a balance of 1.200,00", id="minus-sign-after-an-amount"),
        pytest.param("[T]hen the item is reserved", "when the item is reserved", id="another-letter-in-brackets"),
        pytest.param("option [a] applies", "option applies", id="letter-in-brackets-on-its-own"),
        pytest.param("[Th]e item is reserved", "the item is reserved", id="two-letters-in-brackets"),
        pytest.param("above 10000 euros", "above 1000 euros", id="digit-dropped"),
        pytest.param("above 10000 euros", "above 100,00 euros", id="other-grouping-of-the-same-digits"),
        pytest.param("a total of 12,34", "a total of 1234", id="two-decimals-are-not-thousands"),
        pytest.param("ticket 1234 5678", "ticket 12345678", id="two-numbers-are-not-one"),
        pytest.param("a fee of R$ 50", "a fee of R$ 500", id="amount-after-a-currency-sign"),
        pytest.param("a fee of $ 50", "a fee of \N{EURO SIGN} 50", id="currency-sign"),
        pytest.param("item # 5 on the list", "item #5 on the list", id="space-after-a-sign-that-is-no-currency"),
        pytest.param("a fee of 50 \N{EURO SIGN}", "a fee of 50\N{EURO SIGN}", id="currency-sign-after-the-amount"),
        pytest.param("paid in R$\n\n50 members came", "paid in R$50 members came", id="amount-on-another-line"),
    ],
)
def test_differences_in_words_and_symbols_stay_visible(quoted, source):
    assert normalize(quoted) != normalize(source)


@pytest.mark.parametrize(
    "text",
    [
        f"A claim is approved by the manager \N{EM DASH} not by the employee{APOSTROPHE}s own line manager.",
        "Solicitação de reembolso: até **30 dias** (corridos).",
        "_emphasis_, due_date, a__b and `code` | cell",
        "Stra\N{LATIN SMALL LETTER SHARP S}e and \N{LATIN SMALL LIGATURE FI}nance, "
        "1\N{MASCULINE ORDINAL INDICATOR} and 2\N{FEMININE ORDINAL INDICATOR}, 5\N{NO-BREAK SPACE}%",
        " - leading and trailing - ",
        "See the [cost estimate](annexes/estimate.md) and clause 4[b](ii).",
        "\N{EM DASH} -5 degrees, or a balance of 1.200,00- ",
        "--",
    ],
)
def test_normalizing_twice_changes_nothing(text):
    once = normalize(text)
    assert normalize(once) == once


def test_text_with_nothing_but_marks_becomes_empty():
    assert normalize("") == ""
    assert normalize(f" ** {OPEN}{CLOSE} ... ") == ""


def test_a_long_run_of_blank_lines_is_read_once():
    # Tightening hyphens before collapsing whitespace made this step quadratic:
    # a file padded with blank lines took tens of seconds.
    started = time.perf_counter()
    assert normalize("first" + "\n" * 200_000 + "last") == "first last"
    assert time.perf_counter() - started < 5


def test_a_line_full_of_strikethrough_marks_is_read_once():
    # An opening mark with no closing mark must not be tried against the rest
    # of the line once for every mark that follows it.
    started = time.perf_counter()
    assert normalize("~~struck " * 100_000 + "end") == "~~struck " * 100_000 + "end"
    assert time.perf_counter() - started < 5


def test_a_private_use_character_is_a_separator_and_never_a_join():
    # Private-use characters hold the place of the joins while the text is
    # normalized. One that arrives in the text itself must not pass for a join.
    text, joins = normalize_with_joins(f"paid{chr(0xE000)}in{chr(0xE002)}full")
    assert (text, joins) == ("paid in full", frozenset())
