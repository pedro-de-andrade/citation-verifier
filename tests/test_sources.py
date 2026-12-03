"""Reading sources: HTML to text, files and folders, and what is refused."""

from pathlib import Path

import pytest

from citation_verifier import sources
from citation_verifier.sources import (
    InputError,
    Source,
    collect_source_paths,
    expand_patterns,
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


HIDDEN = "Loans to staff last sixty days."


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(f"<p>Loans last 21 days.</p><p hidden>{HIDDEN}</p>", id="hidden-attribute"),
        pytest.param(f'<p>Loans last 21 days.</p><p style="display:none">{HIDDEN}</p>', id="style-that-hides"),
        pytest.param(f"<p>Loans last 21 days.</p><noscript>{HIDDEN}</noscript>", id="shown-only-without-scripts"),
        pytest.param(f"<p>Loans last 21 days.</p><template><p>{HIDDEN}</p></template>", id="template"),
    ],
)
def test_text_that_a_browser_would_not_show_is_read_all_the_same(page):
    # A known limit: the file is read as text, and nothing is rendered. Telling
    # what a reader sees would take the style sheets and the scripts of the page.
    assert html_to_text(page) == f"Loans last 21 days.\n{HIDDEN}"


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(f"<p>Loans last 21 days.</p><!-- {HIDDEN} -->", id="comment"),
        pytest.param(f'<p>Loans last 21 days.</p><img src="rules.png" alt="{HIDDEN}">', id="text-in-place-of-an-image"),
        pytest.param(f'<p title="{HIDDEN}">Loans last 21 days.</p>', id="text-shown-on-hover"),
    ],
)
def test_what_a_page_keeps_outside_its_text_is_not_read(page):
    assert html_to_text(page) == "Loans last 21 days."


@pytest.mark.parametrize(
    "between",
    [
        pytest.param("<![if !supportLists]>1.<![endif]>", id="section-a-word-processor-writes"),
        pytest.param("<![CDATA[not part of the page]]>", id="cdata-section"),
        pytest.param("<![x]>", id="section-with-a-keyword-nobody-knows"),
        pytest.param("<![ x]>", id="section-with-no-keyword"),
        pytest.param("<![x", id="section-that-is-never-closed"),
        pytest.param("<!x y>", id="declaration-that-is-none"),
    ],
)
def test_a_page_that_is_not_well_formed_is_read_all_the_same(between):
    # The standard library reads the page, and its releases do not all take
    # these marks the same way. Whatever becomes of the mark itself, the text
    # around it is read, and no error comes out of the reader.
    text = html_to_text(f"<p>Loans last 21 days.</p>{between}<p>Renewals are free.</p>")

    assert text.startswith("Loans last 21 days.")
    assert text.endswith("Renewals are free.")


@pytest.mark.parametrize(
    "between",
    [
        pytest.param("<![x]>", id="section-with-a-keyword-nobody-knows"),
        pytest.param("<![ x]>", id="section-with-no-keyword"),
        pytest.param("<![x", id="section-that-is-never-closed"),
    ],
)
def test_a_section_an_older_reader_stops_at_is_skipped_as_a_newer_one_skips_it(between, monkeypatch):
    # Python 3.11.9 and 3.12.10 send every "<![" to a step of the standard
    # library that raises an error at these three. Later releases never call
    # that step. Here the mark is sent there whatever the release runs the
    # tests, so that the way the tool gets past the error is held on all of them.
    class SentWhereOlderReleasesSendIt(sources._TextExtractor):
        def parse_html_declaration(self, i):
            if self.rawdata.startswith("<![", i):
                return self.parse_marked_section(i)
            return super().parse_html_declaration(i)

    monkeypatch.setattr(sources, "_TextExtractor", SentWhereOlderReleasesSendIt)

    page = f"<p>Loans last 21 days.</p>{between}<p>Renewals are free.</p>"
    assert html_to_text(page) == "Loans last 21 days.\nRenewals are free."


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
        pytest.param(
            "<p>before the decision<sup>1</sup> is taken</p>", "before the decision is taken", id="after-a-word"
        ),
        pytest.param(
            "<p>the fee is due<sup>1</sup> in May</p>", "the fee is due in May", id="after-a-word-of-three-letters"
        ),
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
        # Two letters are read as a unit, so a note number after a short word stays.
        pytest.param(
            "<p>the costs go up<sup>2</sup> each year</p>",
            "the costs go up2 each year",
            id="after-a-word-of-two-letters",
        ),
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
    with pytest.raises(InputError, match="not UTF-8 text") as refused:
        read_text(legacy)
    # The message says what to do with a text file in another encoding.
    assert "saved again as UTF-8" in str(refused.value)


def test_a_binary_file_is_refused_with_a_hint(tmp_path):
    scan = tmp_path / "policy.pdf"
    scan.write_bytes(b"%PDF-1.7\n\xe2\xe3\xcf\xd3\n1 0 obj\n")
    with pytest.raises(InputError, match="has to be converted to text first"):
        read_text(scan)


def test_a_missing_file_and_a_folder_are_refused(tmp_path):
    with pytest.raises(InputError, match="absent.md: no such file$"):
        read_text(tmp_path / "absent.md")
    with pytest.raises(InputError, match="is a folder, not a file"):
        read_text(tmp_path)


def test_a_file_the_system_will_not_open_is_refused_with_the_reason_it_gives(tmp_path, monkeypatch):
    locked = tmp_path / "locked.md"
    locked.write_text("Loans last 21 days.\n", encoding="utf-8")

    def refuse(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", refuse)
        with pytest.raises(InputError, match="locked.md: Permission denied$"):
            read_text(locked)


def test_a_page_the_html_reader_gives_up_on_is_refused_with_the_reason_it_gives(tmp_path, monkeypatch):
    page = tmp_path / "rules.html"
    page.write_text("<p>Loans last 21 days.</p>", encoding="utf-8")

    def give_up(self, data):
        # How the standard library stops at markup it cannot go on with.
        raise AssertionError("unexpected '[' char\nin declaration")

    monkeypatch.setattr(sources._TextExtractor, "feed", give_up)
    with pytest.raises(InputError) as refused:
        read_text(page)
    # One line, whatever the reason looks like.
    assert str(refused.value).endswith(
        "rules.html: not HTML that this version of Python can read (unexpected '[' char in declaration)"
    )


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


def in_a_folder_of_rules(tmp_path, monkeypatch, names):
    """Write one small file under each name and go to the folder that holds them."""
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("Loans last twenty-one days.\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)


def test_a_pattern_among_the_sources_stands_for_the_files_and_the_folders_it_matches(tmp_path, monkeypatch):
    names = ("rules-2025/a.md", "rules-2025/notes.csv", "rules-2026/b.txt", "annex.md", "other/c.md")
    in_a_folder_of_rules(tmp_path, monkeypatch, names)

    assert collect_source_paths(["*.md"]) == [Path("annex.md")]
    # A folder that matches is read as a folder given by name: its supported files.
    assert collect_source_paths(["rules-*"]) == [Path("rules-2025/a.md"), Path("rules-2026/b.txt")]
    # A file that matches is taken as it is, like a file given by name.
    assert collect_source_paths(["rules-2025/*"]) == [Path("rules-2025/a.md"), Path("rules-2025/notes.csv")]
    assert collect_source_paths(["**/*.md"]) == [Path("annex.md"), Path("other/c.md"), Path("rules-2025/a.md")]
    with pytest.raises(InputError, match=r"^rules-\*/\*\.html: no file or folder matches this pattern$"):
        collect_source_paths(["rules-*/*.html"])


def test_what_a_pattern_matches_comes_sorted_whatever_order_the_system_lists_it_in(monkeypatch):
    listed = ["notes/b.md", "notes/older/d.md", "notes/a.md"]
    monkeypatch.setattr(sources.glob, "glob", lambda pattern, recursive: listed)

    assert expand_patterns(["notes/**/*.md"]) == ["notes/a.md", "notes/b.md", "notes/older/d.md"]


def test_a_name_that_exists_is_never_read_as_a_pattern(tmp_path, monkeypatch):
    in_a_folder_of_rules(tmp_path, monkeypatch, ("notes[1].md", "notes1.md", "notes2.md"))

    # Read as a pattern, "notes[1].md" would stand for "notes1.md".
    assert expand_patterns(["notes[1].md", "annex.md"]) == ["notes[1].md", "annex.md"]
    assert expand_patterns(["notes[12].md"]) == ["notes1.md", "notes2.md"]
    # One of the three characters is enough to make a pattern.
    assert expand_patterns(["notes?.md"]) == ["notes1.md", "notes2.md"]
    assert expand_patterns(["notes1*"]) == ["notes1.md"]
    with pytest.raises(InputError, match=r"^notes\[3\]\.md: no file matches this pattern$"):
        expand_patterns(["notes[3].md"])


def test_brackets_in_the_name_of_a_folder_are_a_set_once_the_argument_is_a_pattern(tmp_path, monkeypatch):
    # A known limit. The folder exists, but the argument as a whole names no
    # file, so all of it is read as a pattern, the brackets too.
    in_a_folder_of_rules(tmp_path, monkeypatch, ("drafts [old]/a.md",))

    with pytest.raises(InputError, match="no file matches this pattern"):
        expand_patterns(["drafts [old]/*.md"])
    # The way around is to write the opening bracket as a set of its own.
    assert expand_patterns(["drafts [[]old]/*.md"]) == ["drafts [old]/a.md"]


def test_a_source_keeps_normalized_text_and_indexes_runs_of_three_words():
    source = Source.from_text("rules.md", "Loans last 21 days. Loans last longer for staff.")
    assert source.text == "loans last 21 days loans last longer for staff"
    assert source.gram_positions[("loans", "last", "21")] == [0]
    assert source.gram_positions[("loans", "last", "longer")] == [4]
