"""Reading sources: HTML to text, files and folders, and what is refused."""

import pytest

from citation_verifier.sources import (
    InputError,
    Source,
    collect_source_paths,
    html_to_text,
    read_text,
)

PAGE = """<!DOCTYPE html>
<html><head><title>Lending rules</title>
<style>p { color: red; }</style>
<script>var note = "not part of the page text";</script></head>
<body>
<h1>Reading room</h1>
<p>Each member may bor<b>row</b> up to <em>six</em> items &amp; two magazines.</p><p>Loans last 21&nbsp;days.</p>
<ul><li>Renewals are free</li><li>Late returns pause the card</li></ul>
<table><tr><th>Item</th><th>Loan period</th></tr><tr><td>Book</td><td>21 days</td></tr></table>
</body></html>"""


def test_html_becomes_one_block_per_line():
    assert html_to_text(PAGE).split("\n") == [
        "Lending rules",
        "Reading room",
        "Each member may borrow up to six items & two magazines.",
        "Loans last 21 days.",
        "Renewals are free",
        "Late returns pause the card",
        "| Item | Loan period",
        "| Book | 21 days",
    ]


def test_table_cells_stay_apart_when_their_end_tags_are_left_out():
    page = "<table><tr><th>Item<th>Loan period<tr><td>Book<td>21 days</table>"
    assert html_to_text(page) == "| Item | Loan period\n| Book | 21 days"


def test_a_form_caption_does_not_fuse_with_the_text_around_it():
    page = "<fieldset>Borrower<legend>Contact details</legend>Name and card number</fieldset>"
    assert html_to_text(page) == "Borrower\nContact details\nName and card number"


def test_script_and_style_are_not_page_text():
    text = html_to_text(PAGE)
    assert "not part of the page text" not in text
    assert "color" not in text


def test_html_is_converted_by_suffix_and_other_files_are_read_as_they_are(tmp_path):
    page = tmp_path / "rules.HTML"
    page.write_text("<p>Loans last <b>21</b> days.</p>", encoding="utf-8")
    note = tmp_path / "rules.md"
    note.write_text("\N{BYTE ORDER MARK}Loans last **21** days.\n", encoding="utf-8")

    assert read_text(page) == "Loans last 21 days."
    assert read_text(note) == "Loans last **21** days.\n"


def test_a_paragraph_wrapped_in_the_file_stays_one_block():
    page = "<p>Loans last\n   twenty-one\n days.</p><p>Second<br>line</p>"
    assert html_to_text(page) == "Loans last twenty-one days.\nSecond\nline"


@pytest.mark.parametrize(
    ("page", "text"),
    [
        pytest.param("<p>before the decision<sup>1</sup> is taken</p>", "before the decision is taken", id="after-a-word"),
        pytest.param("<p>the end of the shift<sup>[2]</sup> and</p>", "the end of the shift and", id="in-brackets"),
        pytest.param(
            '<p>until it is signed.<sup><a href="#note-3">3</a></sup> Then</p>',
            "until it is signed. Then",
            id="after-a-full-stop-and-inside-a-link",
        ),
        pytest.param("<p><sup>1</sup> Kept with the file.</p>", "Kept with the file.", id="where-the-note-begins"),
        pytest.param("<p>a fee of 12 euros<sup>[4]</sup></p>", "a fee of 12 euros", id="where-the-block-ends"),
    ],
)
def test_a_raised_note_number_is_left_out(page, text):
    assert html_to_text(page) == text


@pytest.mark.parametrize(
    ("page", "text"),
    [
        pytest.param("<p>an area of 25 m<sup>2</sup> per desk</p>", "an area of 25 m2 per desk", id="unit"),
        pytest.param("<p>about 10<sup>3</sup> boxes</p>", "about 103 boxes", id="power-of-ten"),
        pytest.param("<p>E = mc<sup>2</sup></p>", "E = mc2", id="formula"),
        pytest.param("<p>on the 1<sup>st</sup> of May</p>", "on the 1st of May", id="ordinal"),
        pytest.param("<p>charged at 1.5<sup>1</sup> euros</p>", "charged at 1.51 euros", id="after-a-digit"),
        pytest.param("<p>ordered in 2019<sup>2024</sup></p>", "ordered in 20192024", id="four-digits"),
    ],
)
def test_raised_text_that_may_belong_to_the_sentence_stays(page, text):
    assert html_to_text(page) == text


@pytest.mark.parametrize(
    ("page", "text"),
    [
        pytest.param(
            "<p>Renewals are free<sup>1 and late returns pause the card.</p><p>Loans last 21 days.</p>",
            "Renewals are free1 and late returns pause the card.\nLoans last 21 days.",
            id="words-after-the-number",
        ),
        pytest.param(
            "<p>Renewals are free<sup>1</p><p>Loans last 21 days.</p>",
            "Renewals are free1\nLoans last 21 days.",
            id="the-block-ends-first",
        ),
        pytest.param("<p>Renewals are free<sup>1", "Renewals are free1", id="the-page-ends-first"),
        pytest.param(
            "<table><tr><td>Book<sup>1<td>21 days</table>",
            "| Book1 | 21 days",
            id="the-cell-ends-first",
        ),
    ],
)
def test_a_raised_tag_left_open_loses_no_text(page, text):
    assert html_to_text(page) == text


def test_a_file_that_is_not_utf8_is_refused(tmp_path):
    legacy = tmp_path / "old.txt"
    legacy.write_bytes("solicitação".encode("latin-1"))
    with pytest.raises(InputError, match="not UTF-8 text"):
        read_text(legacy)


def test_a_binary_file_is_refused_with_a_hint(tmp_path):
    scan = tmp_path / "policy.pdf"
    scan.write_bytes(b"%PDF-1.7\n\xe2\xe3\xcf\xd3\n1 0 obj\n")
    with pytest.raises(InputError, match="has to be converted to text first"):
        read_text(scan)


def test_a_missing_file_and_a_folder_are_refused(tmp_path):
    with pytest.raises(InputError, match="absent.md"):
        read_text(tmp_path / "absent.md")
    with pytest.raises(InputError, match="is a folder, not a file"):
        read_text(tmp_path)


def test_hidden_files_and_folders_are_not_sources(tmp_path):
    (tmp_path / "rules.md").write_text("a", encoding="utf-8")
    (tmp_path / ".draft.md").write_text("b", encoding="utf-8")
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache" / "README.md").write_text("c", encoding="utf-8")

    assert collect_source_paths([str(tmp_path)]) == [tmp_path / "rules.md"]


def test_a_folder_stands_for_its_source_files_in_a_stable_order(tmp_path):
    (tmp_path / "b.md").write_text("b", encoding="utf-8")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "scan.pdf").write_bytes(b"%PDF")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "c.html").write_text("<p>c</p>", encoding="utf-8")

    found = collect_source_paths([str(tmp_path)])

    assert [path.relative_to(tmp_path).as_posix() for path in found] == ["a.txt", "b.md", "sub/c.html"]


def test_a_file_named_twice_is_used_once(tmp_path):
    source = tmp_path / "a.md"
    source.write_text("a", encoding="utf-8")
    assert collect_source_paths([str(source), str(tmp_path), str(source)]) == [source]


def test_a_missing_source_and_an_empty_folder_are_refused(tmp_path):
    with pytest.raises(InputError, match="no such file or folder"):
        collect_source_paths([str(tmp_path / "absent")])
    with pytest.raises(InputError, match="no source file in this folder"):
        collect_source_paths([str(tmp_path)])


def test_a_source_keeps_normalized_text_and_indexes_runs_of_three_words():
    source = Source.from_text("rules.md", "Loans last 21 days. Loans last longer for staff.")
    assert source.text == "loans last 21 days loans last longer for staff"
    assert source.gram_positions[("loans", "last", "21")] == [0]
    assert source.gram_positions[("loans", "last", "longer")] == [4]
