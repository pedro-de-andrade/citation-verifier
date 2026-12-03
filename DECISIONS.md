# Decision log

What was chosen, what was set aside, and why — in the order the decisions were made.
Each entry is short on purpose: enough to defend the choice, not to retell the project.

This tool is a public rewrite of a checker first built inside a private knowledge-base
project. Lessons carried over from there are marked as such. Nothing measured there is
presented as a result of this repository.

---

## 1. Sources are declared by whoever runs the check

*2026-12-02*

**Decision.** The sources of a document are the files named on the command line
(`--source`). A folder stands for every supported file inside it. Files and folders
whose name starts with a dot are skipped: they are tooling (version control, caches),
not sources.

**Set aside.** Reading the sources out of the document itself (links, footnotes,
bibliography).

**Why.** In an audit, the auditor chooses the evidence; the audited document does not.
Declared sources work with any text and ask for no writing convention. Every way a
document can point to a source would be one more parsing rule, and one more way to be
wrong. Reading sources from the document can be added later on top of this, without
touching the core.

**Known limit.** A quotation is searched in all declared sources. The answer is "this
passage exists in one of the sources, and in which one", not "it exists in the source
the sentence attributes it to".

**Safeguard.** A document is never used as its own source, even when it sits in a
declared folder. Otherwise every quotation would match itself.

## 2. Version 1 reads local files: plain text, Markdown and HTML

*2026-12-02*

**Decision.** Sources are local files. `.html` and `.htm` are converted to text with
the Python standard library; anything else is read as UTF-8 text.

**Set aside.** Fetching a source from a URL. PDF.

**Why.** HTML is how a source usually exists in practice (a saved page), and converting
it needs no third-party package. Fetching from the network would break the promise of
"same input, same result": pages change, sites block automated clients, connections
fail. PDF extraction needs a third-party library and loses text in ways that would
surface here as false alarms.

**Known limits.** UTF-8 only. Text that exists only inside an image cannot match.

## 3. A failed quotation is reported by default and blocks only with `--strict`

*2026-12-02*

**Decision.** By default the tool reports and exits with status 0. With `--strict` it
exits with status 1 when at least one quotation fails. Status 2 means the command could
not run (bad arguments, unreadable file). Only `fail` blocks; `stitched`, `short` and
`artifact` never do, and neither does `bracketed` (entry 33).

**Set aside.** Always blocking. Never blocking.

**Why.** A failure is a pointer for a reviewer, not a verdict: some alarms are
formatting differences that normalization does not cover yet. Someone trying the tool
should not get a broken pipeline for it; a team that wants a gate turns the gate on.

## 4. Internal citations are deferred

*2026-12-02*

**Decision.** Version 1 does not tell "quoted from another document of the same
collection" apart from "not found in the sources".

**Set aside, for now.** An option to also search given folders and report such matches
as internal citations.

**Why.** It matters only to someone who keeps a collection of documents that quote each
other. It adds a state to explain without strengthening the core promise, and it can be
added later without rework.

## 5. Examples are in English, plus one small Portuguese example

*2026-12-02*

**Decision.** English is the main language of the examples. One small Portuguese
example sits next to them.

**Set aside.** English only.

**Why.** The audience is international. The Portuguese example proves a real capability
— matching text with and without accents — and shows the tool is not English-only.
Portuguese appears only as example and test data; code, comments and documentation stay
in English.

---

## 6. No AI, no third-party runtime dependency, same input → same output

*2026-12-02*

**Decision.** The check is text comparison built on the Python standard library alone.
Wherever ordering can reach the output, the code uses ordered structures (lists,
insertion-ordered dictionaries) and explicit tie-breaks.

**Set aside.** Semantic similarity (embeddings or a language model as the judge).

**Why.** A quotation claims to be literal, and literal is a question a machine can
answer exactly. A semantic judge would accept paraphrase as quotation, would need a
model to run, and could change its answer between versions.

**Lesson carried over.** The private predecessor once used an unordered set in its
closest-passage search and printed different output for the same input on different
runs. A test here runs the command under different hash seeds and compares the output
byte for byte.

## 7. Minimum length of 30 characters; false alarms are fixed in normalization

*2026-12-02*

**Decision.** A fragment shorter than 30 characters after normalization is counted as
`short` and not checked. `--min-length` changes the threshold for experiments.

**Why.** At that length a quoted string is a term or a label, not a citation: finding
it in the source proves nothing, and not finding it proves nothing either.

**Lesson carried over.** When a false alarm shows up, tune normalization. Never lower
the threshold to make an alarm go away.

## 8. Normalization: what is ignored and what is not

*2026-12-02*

**Decision.** Both sides of every comparison go through the same normalization.

- *Ignored:* accents, letter case, whitespace, sentence punctuation and brackets, the
  style of quotation marks and dashes, spaces around hyphens, Markdown emphasis and
  code marks, table bars, invisible characters, trademark signs (™ ® ℠), and an
  editorial `(sic)`.
- *Kept:* digits, underscores inside identifiers, and symbols that carry meaning
  inside a sentence (`% / & + = # @ $`).

**Why.** These are the differences a faithful quotation may have from its source
without changing a word.

**Trade-off accepted.** Tolerance has a cost: a change that touches only accents or
punctuation is not detected. The tool targets changed, dropped and invented words.

**Left out.** Normalization rules that existed only for the conventions of the private
predecessor. A new rule is added here when an example in this repository shows the
false alarm it removes.

**Added since.** Entries 20 to 30, each from an example in `evaluation/`.

## 9. Quotation marks pair up in order of appearance, line by line

*2026-12-02*

**Decision.** Straight (`"…"`) and curly (`“…”`) double quotation marks are paired in
the order they appear on a line, whatever lies between them; length is judged
afterwards. Curly marks have a direction, so a curly pair never holds another opening
mark. What does not pair is an `artifact` — counted and listed, not judged: a mark
with no partner, or a pair whose content reads like the text *between* two quotations.

**Set aside.** Pairing only stretches that are long enough: a short quoted term then
shifts every pair that follows it on the line.

**Why.** A stretch the tool could not delimit must never look like a stretch it
checked. Counting it apart keeps the two visibly different.

**Known limits.** A quotation must open and close on the same line. Single quotation
marks, guillemets and block quotes are not read as quotations. Neither are the
conventions that open with a low mark (`„…“`) or use the same mark on both sides
(`”…”`): their marks show up as artifacts.

## 10. A stitched quotation is `ok` only when its fragments sit in one source, in order

*2026-12-02*

**Decision.** A quotation with omission marks (`…`, `...`, `[...]`, `(...)`, and since
entry 26 `. . .`) is split at those marks. Every fragment of 30 characters or more
must exist; shorter fragments are skipped and counted.

- `ok` — one source holds all the fragments, in the order quoted.
- `stitched` — every fragment exists, but in different sources or in another order. It
  does not fail, and it is listed so a reviewer can look.

**Why.** An omission mark promises "the same passage, with something left out".
Fragments gathered from different places are literal one by one, and still not that
promise.

## 11. A failure comes with the closest passage and a score

*2026-12-02*

**Decision.** For a fragment that was not found, runs of three words vote for where in
each source the fragment would begin. The vote only shortlists: the few best-voted
places are each aligned with the fragment word by word, and the one most similar to it
is shown. The score is the character-level similarity between the two, from 0 to 1,
rounded down. When no run of three words from the fragment occurs in any source, there
is no candidate. When the letters of the fragment are in a source, but only inside
longer words or numbers (entry 14), that place is the closest passage, and it is shown
with those words in full.

**Set aside.** Fuzzy-matching the fragment against the whole source (slow on large
sources, no clear rule between equal candidates).

**Why.** The pair "closest passage + score" is what makes a failure quick to judge: a
high score next to a nearly identical passage is an altered quotation; no candidate at
all is the usual signature of an invented one.

**Known limit.** The index of three-word runs is kept in memory and is many times the
size of the text it covers. It is built only when a quotation fails, and then for every
source. That suits sources of a few megabytes; a leaner layout waits for a measured
need.

## 12. A page title is part of the source text

*2026-12-02*

**Decision.** The `<title>` of an HTML source is kept as a line of its text, so quoting
a title is an ordinary match.

**Set aside.** A separate "matched the title" state.

**Why.** The predecessor stored titles and bodies apart and needed that state. Here a
source is one file, and its title is inside it.

## 13. MIT license

*2026-12-02*

**Decision.** The repository is published under the MIT license.

**Set aside.** Apache-2.0. Publishing with no license.

**Why.** MIT is one short page and the most common choice for a project of this size:
anyone may try, reuse and adapt the tool as long as the copyright notice stays.
Apache-2.0 adds an explicit patent grant and more formality than a small
text-comparison tool needs. With no license, nobody could legally reuse the code, which
defeats the point of publishing it.

## 14. A quotation begins and ends between words

*2026-12-02*

**Decision.** A fragment matches only where it begins and ends between words of the
source. Three things count as one piece that a quotation may not cut:

- a run of letters and digits — `approved claims` is not in `Unapproved claims`, and
  `exceed 18` is not in `exceed 180`;
- a number with the marks written inside it — `2,000`, `3.5`, `10:30`, `10/12/2026`,
  `10-20` (with a hyphen or an en dash);
- a hyphenated word — `non-refundable`, `twenty-one`.

The text that is compared does not change (entry 8): the rule only refuses a place
where the match would cut one of these. A quotation refused this way is a `fail`,
reported next to the whole words it cut.

**Set aside.** Matching the letters wherever they are, as the predecessor did. Whole
words only, with numbers and hyphenated words left open: on the cases in
`tests/test_whole_words.py`, that still passes `above 2` against `above 2,000` and
`refundable` against `non-refundable`. A third-party library that implements Unicode
word segmentation in full (entry 6).

**Why.** "The letters are somewhere in the source" is weaker than what a reader takes
`ok` to mean: a cut can invert a sentence or change an amount. The rule follows the
default word boundaries of the Unicode standard (UAX #29), the definition browsers use
when a link has to land on a quoted passage: letters and digits hold together, and so
does a number around its separators. The hyphen is the one deliberate departure. The
standard leaves it out because a search should find a word inside a compound, and it
tells implementers to adjust for other uses; a checker has the opposite need.

**Known limits.**

- Leaving whole words out is still possible: `refundable after thirty days` is
  literally in `not refundable after thirty days`. No text comparison can tell a fair
  cut from an unfair one. The tool states that the quoted words are in the source, in
  that order — not that the cut is fair.
- An apostrophe separates words, so `the manager can` passes against `the manager
  can't`. Treating it as part of the word would raise false alarms on French and
  Italian elisions (`l'objectif`), a case the standard itself calls ambiguous.
- Thousands grouped by a space (`12 500`) cannot be told from two numbers in a row.
- A hyphen between a digit and a letter does not join — `Step 2-Submit the claim` is a
  label followed by a sentence — so `10-day` can still be cut.
- The rule covers the alphabets that have capital letters (Latin, Greek, Cyrillic and
  others) and the digits of any script. Other writing systems are matched as before:
  several of them do not separate words with spaces, and telling those apart needs
  data the standard library does not carry.
- It is stricter than before in three places a reader may find surprising: a quotation
  that ends right before a footnote number glued to the last word, `30` quoted from
  `30kg`, and `1.500` quoted from `1.500,00`. In each of them the report shows the
  whole piece next to the quotation.

## 15. The project is called `citation-verifier`

*2026-12-02*

**Decision.** One name everywhere: the repository, the name the tool installs under and
the command (`python -m citation_verifier`).

**Set aside.** `llm-citation-verifier`, the working name. A name built on "quote".

**Why.** The working name already belongs to an unrelated tool on PyPI, and an `llm-`
prefix is how the plugins of an existing command-line tool are named: this project
would read as one of them. "Quote" is the more exact word for what is checked, but it
also means a price quotation. `citation-verifier` was free on PyPI when this was
decided and is what the code already used. What sets the tool apart from others with
similar names — it checks quoted passages word for word, without a model — belongs in
the first line of the README, not in the name.

## 16. The tool is measured on a labelled set, and the key is closed before it runs

*2026-12-02*

**Decision.** `evaluation/` holds sample documents with their sources, an answer key
with one row per quotation, and a command, `python -m evaluation`, that runs the tool
on the set and counts how often it says what the key says. The verdict of a quotation
is the one a reviewer reaches with the document and the sources open, by the rules of
`evaluation/LABELING.md`. The key was committed before the tool was first run on the
set. After that a label changes only with a recorded reason.

**Why.** Without a key, "it works" is an impression. With a key written after looking
at the output, it is a description of the output. The order of the commits shows which
came first.

**How the key was checked.** Every quotation was written to carry its verdict, so the
first labelling is by construction. A second labelling was made by a language model
that was given only the guide, the documents, the sources and the list of quotations.
Where the two differed, `evaluation/adjudication.csv` records both verdicts, the
decision and the reason, also when the label stayed.

**Set aside.** Scoring the tool on `examples/`: too few quotations to count anything.
A key made from the tool's own output and corrected by hand: it leans toward whatever
the tool already does. Real texts written by a model: the texts and their sources
would have to be publishable, and somebody would still have to write the key.

**Known limits.**

- The set is constructed. Its author chose the difficulties that go in, and wrote the
  documents, the sources and the key. The counts describe the tool on this set. They
  are not an estimate for other texts.
- The second labelling was made by a language model, not by a second person.
- Half of the documents are marked `held-out`: a rule is written against the other
  half and then counted on both. That half is not blind, since one author wrote both
  halves knowing the difficulties. It shows only that a rule written for one sentence
  also holds for another.

## 17. What the key calls faithful: the same words, however they are typeset

*2026-12-02*

**Decision.** The key compares a quotation with its source word by word. Differences
of case, punctuation, formatting and number format leave it `faithful`. So does what
the format of a source adds to its text: the address of a link, a footnote mark, text
struck out, a word divided at the end of a line, a page footer in the middle of a
sentence. A word replaced, a number changed, a cut inside a word, passages joined, or
an omission that removes a limit make it `altered`.

**Why.** The key has to say what a careful reader says, not what the tool can do. The
first list is what style guides let a quotation change without notice (APA, 7th
edition, 8.31; Chicago, 13.7). Every difficulty the tool was known to stumble on is in
the set, labelled as a reader would label it, and counts against the tool.

**Open to challenge.** Two rules of the guide are judgment calls. Both are visible in
the key, so a reader who disagrees can count again.

- A numeral written out as a word, or the reverse, is `altered` (kind `written out`).
- A marked omission is fair while what stays is still true according to the source.
  This test was added after the second labelling: the two labellings differed only on
  quotations with a marked omission.

## 18. Three rates, each on the base least favourable to the tool

*2026-12-02*

**Decision.** The report gives three rates and prints the counts behind each one.

- *Detection*: wrong quotations (altered or fabricated) reported as `fail`, out of
  all wrong quotations, judged or not.
- *False alarms*: faithful quotations reported as `fail` or `stitched`, out of the
  faithful quotations the tool judged.
- *Not judged*: quotations left as `short`, as an artifact, or not read at all, out
  of all quotations.

A quotation the tool did not read from its opening mark to its closing mark counts as
not judged, unless the tool failed a piece of it. Stitched and misattributed
quotations are counted apart.

**Why.** One percentage hides the quotations the tool never judged, and a tool that
skips what is hard looks accurate on the rest. Counting what was skipped against
detection, and leaving it out of the base of false alarms, gives each rate its least
flattering reading. A rate of zero is printed as a limit: no false alarm in `n`
quotations supports "below 3 in `n`", not "never".

**Set aside.** One accuracy figure. Precision and recall under those names: the reader
would have to be told which outcome is the positive one, and the counts say the same
thing. Confidence intervals: the set is not a sample of anything, so an interval would
claim more than the counts can.

**Known limit.** A misattributed quotation never counts as judged right. The tool
checks a document against every source it is given and cannot know which one the
document names.

**Added since.** Entry 33: a faithful quotation reported as `bracketed` passes, so it
is no false alarm. The report counts it apart, right under that rate.

## 19. The report of the measurement is pinned in the repository

*2026-12-02*

**Decision.** `evaluation/report.txt` is what `python -m evaluation --save` writes. A
test fails when the command prints anything else.

**Why.** A change to the tool that moves a count shows up as a change to that file in
the same commit, so "measured before and after" is a diff anyone can read. The report
is plain ASCII, with no date, path or version in it: the same set gives the same bytes
on any machine.

## 20. A Markdown link is read as its text

*2026-12-02*

**Decision.** `[text](address)` is compared as `text`, and so is an image,
`![text](address)`. The address goes only when what stands in the round brackets looks
like one: no space in it, and a slash, a dot, a hash sign or a colon somewhere. A title
in double quotes may follow it.

**Why.** Whoever reads the page sees the words of a link and quotes them without its
address. Every quotation of the labelled set that runs across a link failed
(`procurement-brief-03` and `survey-findings-20` in the tuning half).

**Measured.** `python -m evaluation`, before and after: false alarms 27 → 23 of 94
(tuning 14 → 12 of 46, held-out 13 → 11 of 48). Detection stayed at 73 of 96.

**Set aside.** Dropping the round brackets after any pair of square brackets. That
reads `clause 4[b](ii)` and `clause 4[b](iii)` as the same text, so a changed reference
passes; `tests/test_false_alarms.py` keeps that case. A Markdown parser: a third-party
dependency (entry 6), for one construct.

**Known limits.**

- A link whose address is one bare word, `[the guide](guide)`, keeps its address, and
  a quotation across it still fails. So do a reference-style link (`[text][ref]`), an
  address in angle brackets and a title in single quotes.
- Every text is read the same way (entry 8), Markdown or not. Text that only looks
  like a link, such as `rates[i](2.5)`, loses its round brackets on both sides, and a
  change inside them is not seen.

## 21. A footnote mark in Markdown is not a word of the sentence

*2026-12-02*

**Decision.** A footnote mark, `[^1]` or `[^label]`, is dropped wherever it stands.
So is the mark that opens the note, `[^1]:`. The text of the note stays: it is text of
the source and may be quoted.

**Why.** The mark points to a note. Whoever quotes the sentence leaves it out, and the
labelling guide calls that faithful. In the tuning half, `60 days[^1] from its date`
failed the quotation that says `60 days from its date` (`procurement-brief-07`).

**Measured.** `python -m evaluation`, before and after: false alarms 23 → 21 of 94
(tuning 12 → 11 of 46, held-out 11 → 10 of 48). Detection stayed at 73 of 96.

**Set aside.** Dropping only a mark with a number in it. The syntax takes any label
without a space, and the example of the held-out half uses a word (`[^trial]`).

**Known limit.** A character class of a regular expression that excludes characters,
`[^abc]`, is written the same way. It is dropped on both sides, and a change inside it
is not seen.

## 22. Text struck out in Markdown is not what the source says

*2026-12-02*

**Decision.** `~~text~~` is dropped together with the words inside it, when both marks
stand on one line and touch the text they enclose.

**Why.** Struck text shows what was taken out. The source no longer says it, and the
labelling guide takes the sentence without it as the current wording. In the tuning
half the release notes strike out a clause in the middle of a sentence, and the
quotation of the sentence as it now reads failed (`release-memo-06`).

**Measured.** `python -m evaluation`, before and after: false alarms 21 → 19 of 94
(tuning 11 → 10 of 46, held-out 10 → 9 of 48). Detection stayed at 73 of 96.

**Set aside.** Dropping the marks and keeping the words. The quotation of the current
wording skips the struck words, so it would still not be found; and a quotation of the
struck words would pass as if the source still said them.
`tests/test_false_alarms.py` keeps that second case.

**Known limits.**

- A document that quotes the old wording on purpose gets a `fail`. The closest passage
  shows the sentence as it now reads.
- Struck text that runs over a line break, the form with one tilde, and struck text in
  an HTML source (`<del>`, `<s>`) are still read as text.

## 23. A raised number in HTML is read as a note mark, unless it may be an exponent

*2026-12-02*

**Decision.** When an HTML source is read, the content of `<sup>` is left out if it
is a whole number of up to three digits, bare or in square brackets. A bare number
stays when it comes right after a digit or after one or two letters: there it is read
as an exponent (`10` raised to `3`, `m2`, `km2`, `x2`). Any other raised text stays.

**Why.** A note number set right after a word reads as part of it once the tags are
gone: `escrito<sup>1</sup>` became `escrito1`, and the quotation without the number
failed (`month-end-pt-closing-08`, tuning half). In HTML the tag says the number is
raised. Plain text does not, which is why the same difference there stays a limit.

**Measured.** `python -m evaluation`, before and after: false alarms 19 → 16 of 94
(tuning 10 → 9 of 46, held-out 9 → 7 of 48). Detection stayed at 73 of 96.

**Set aside.** Leaving out every `<sup>`: `25 m<sup>2</sup>` would read `25 m`, and a
quotation that drops the exponent would pass; `tests/test_false_alarms.py` keeps that
case. Leaving out every raised number: `10<sup>3</sup>` would read `10`.

**Known limits.**

- After a digit a raised number stays, so a note number set right after an amount is
  still read as one more digit of it.
- The line between a word and a unit is three letters: a note number after `do` or
  `em` stays, and an exponent after `sec` is left out.
- Note marks that are not a number (`*`, a dagger, a letter), several numbers in one
  mark (`1,2`), and a note number that is not in `<sup>` are read as text.

## 24. A hyphen at the end of a line may belong to the word or not

*2026-12-02*

**Decision.** A hyphen that ends a line of a source, with letters right before it and
the rest of the word on the next line, is left out of the compared text, and its place
is kept. A quotation is found whether it writes a hyphen at that place or not: `fork-`
followed by `lift` is found by `forklift` and by `fork-lift`. Each such place is read
on its own. The word stays one piece, so a quotation may not begin or end there
(entry 14).

**Why.** Text converted from a PDF divides words to fit the line, and nothing in the
file says which hyphens were added: `fork-` and `lift` are one word divided, `high-`
and `visibility` are a compound broken at its own hyphen. The source was read as
`fork-lift`, and the quotation that says `forklift` failed (`warehouse-summary-05`,
tuning half). The rule also closes a gap: until now a quotation could end at `fork`.

**Measured.** `python -m evaluation`, before and after: false alarms 16 → 13 of 94
(tuning 9 → 7 of 46, held-out 7 → 6 of 48). Detection stayed at 73 of 96.

**Set aside.**

- Removing that hyphen always: `high-visibility`, which passed, would fail
  (`warehouse-onboarding-01`).
- Reading the whole source twice, once with every such hyphen and once without: a
  quotation that runs across a divided word and a broken compound is in neither
  reading. `tests/test_line_hyphens.py` keeps that case.
- A list of words to decide each case: one list for each language, and a dependency
  (entry 6).

**How it was checked.** A test writes out every reading of a random text, hyphen by
hyphen, searches each one as plain text, and compares the answers with the search.

**Known limits.**

- Both spellings pass at every such place, so `highvisibility` is accepted against
  `high-` and `visibility`. No word changes.
- The word has to go on in the next line. Divided across an empty line or a page
  footer, it stays in two pieces.
- Letters on both sides only: `10-` followed by `day` is read as before.

## 25. A dash at the edge of a passage is dropped, unless it touches a number

*2026-12-02*

**Decision.** Dashes and hyphens at the two ends of a compared passage are dropped: a
list marker copied along with the item, a dash left where the sentence was cut. One
stays when it touches a number: at the start before a number or an amount (`-5`,
`-R$ 50`), at the end after a digit (`1.200,00-`).

**Why.** A quotation copied from a list with its marker, `- Suppliers must report…`,
failed against an HTML source, where the list has no marker in the text
(`procurement-brief-20`, tuning half). Next to a number the same character may be a
minus sign, and ledgers print a negative amount with the sign after the digits.
Dropping it there would let a changed sign pass.

**Measured.** `python -m evaluation`, before and after: false alarms 13 → 11 of 94
(tuning 7 → 6 of 46, held-out 6 → 5 of 48). Detection stayed at 73 of 96.

**Set aside.** Dropping every dash at an edge: `-5 degrees or lower` would pass
against a source that says `5 degrees or lower`. `tests/test_false_alarms.py` keeps
that case and the one with the sign after the amount.

**Known limits.**

- A list marker before an item that begins with a number stays, and that quotation
  still fails against a source that has no marker.
- A bullet that is not a dash (`•`) left inside the marks is still read as text.

## 26. Omission marks set apart by spaces split a quotation like the others

*2026-12-02*

**Decision.** Three or more dots with one space between them, `. . .`, are an
omission mark, bare or in brackets, like `...` and `…` (entry 10). The space may be a
no-break space.

**Why.** Some style guides set the dots apart. Written that way, the mark was read as
punctuation, the two fragments as one unbroken passage, and the quotation failed. The
set has two quotations with this mark, one in each half: a faithful one
(`procurement-review-12`) and an altered one (`release-memo-03`). Both failed, the
second for a reason that had nothing to do with what is wrong with it.

**Measured.** `python -m evaluation`, before and after: false alarms 11 → 10 of 94
(tuning 6 → 6 of 46, held-out 5 → 4 of 48). Detection 73 → 72 of 96 (tuning 38 → 37
of 49, held-out unchanged).

**Trade-off accepted.** The detection lost is `release-memo-03`: its omission hides a
condition, and every word it keeps is in the source, in order. Written with `...` it
already passed. Whether an omission is fair is not something the tool judges (entries
10 and 14), and the key counts that against detection (entry 17). Keeping the failure
would mean keeping a false alarm to hold on to a detection made by accident.

**Known limit.** Dots set two or more spaces apart, or with a thin space between
them, are still read as punctuation.

## 27. One letter in square brackets at the head of a word is that letter

*2026-12-02*

**Decision.** `[T]he` is compared as `The`: one letter in square brackets, with the
rest of the word right after it, loses its brackets.

**Why.** Whoever quotes may change the case of the first letter to fit the sentence,
and marks the change with brackets. The word is the same. The brackets used to cut it
in two, `[T]he` was compared as `t he`, and the quotation failed
(`warehouse-summary-14`, tuning half).

**Measured.** `python -m evaluation`, before and after: false alarms 10 → 9 of 94
(tuning 6 → 5 of 46, held-out unchanged at 4 of 48). Detection stayed at 72 of 96.

**Known limits.** The letter is compared, not ignored: `[T]hen` does not pass for
`when`. Two letters or more in brackets (`[Th]e`) are still read as a word apart.

## 28. Words added in square brackets are set aside when the source uses them nearby

*2026-12-03*

**Decision.** A quotation that fails is read once more without the words it holds in
square brackets. It passes when two things are true. What stands outside the brackets
is in one source, in the order quoted, with nothing missing where the brackets were.
And that source uses every bracketed word within 300 characters of the passage. The
brackets must hold a word of four letters or more, and no digit.

**Why.** Brackets mark what whoever quotes added so that a passage reads on its own:
`they [the drivers] would use a shuttle`. The source does not have those words in that
place, and the quotation failed (`release-memo-02`, tuning half). A clarification
names something the source is talking about right there, which is what the second
condition asks for. Brackets can add, never replace: `six items` quoted as `[twelve]
items` leaves a gap where `six` was, and fails.

**Measured.** `python -m evaluation`, before and after: false alarms 9 → 7 of 94
(tuning 5 → 4 of 46, held-out 4 → 3 of 48). Detection stayed at 72 of 96.

**Set aside.** Dropping whatever stands in square brackets. `[not]` would pass, and so
would `Existing passwords [of administrators] keep working until they expire`
(`release-support-10`), which the key calls altered: the source says nothing about
administrators there. Reading the brackets as text, as before: every clarified
quotation fails.

**Open to challenge.** The two limits are judgment calls. The set does not settle
them: with `NEARBY` in `citation_verifier/verify.py` set to anything from 100
characters to the whole source, and `MIN_ADDED_WORD` to anything from one to six
letters, `python -m evaluation` prints the same counts. 300 characters is about a
paragraph on each side. Four letters keeps out `[not]` and `[no]`, and their
Portuguese counterparts.

**Known limits.**

- The check is about where the added words come from, not about what they do to the
  sentence. A longer word that turns it around, such as `[never]`, passes when the
  source uses it nearby.
- A fair clarification whose word the source uses only farther away still fails, and
  so does one that holds a number (`[the 2023 survey]`).
- The report did not tell an `ok` reached this way from any other. Since entry 33 it
  does: such a quotation is reported as `bracketed`.
- Without the added words the quotation must still be 30 characters long (entry 7).
  When it is not, it stays a `fail`.

## 29. A number with no mark between its thousands is compared in groups of three

*2026-12-03*

**Decision.** A run of four digits or more is compared in groups of three counted
from the right, the form a number written with marks already takes: `10000`,
`10,000`, `10.000` and `10 000` are the same text. The places between the groups join
one number (entry 14), so a quotation may not begin or end there.

**Why.** The source says `1,240 employees`, the quotation says `1240 employees`, and
it failed (`survey-findings-02`, tuning half). The labelling guide calls a number
written in another format faithful.

**Measured.** `python -m evaluation`, before and after: false alarms 7 → 5 of 94
(tuning 4 → 3 of 46, held-out 3 → 2 of 48). Detection stayed at 72 of 96.

**Set aside.** Taking the marks out of a number that has them, so that `10,000`
becomes `10000`. That changes the text of every number written with marks: `10 000`
would stop matching `10,000`, which it matches today, and a number could no longer be
kept whole by the rule of entry 14. Grouping the digits adds a way of matching and
takes none away.

**Known limits.**

- Every mark between two digits is compared alike (entry 8), so a decimal point is not
  told from a thousands mark: `2.500` and `2500` are the same text, in any language.
- `1 240` written as two numbers is the same text as `1240` (entry 14).
- The report prints a passage the way it is compared: a year in a failed quotation
  shows as `2 023`.

## 30. The space between a currency sign and its amount is not compared

*2026-12-03*

**Decision.** Spaces between a currency sign and the digits that follow it on the
same line are dropped: `R$ 50.000,00` and `R$50.000,00` are the same text. A currency
sign is whatever Unicode classes as one (`$`, `€`, `£`, `¥` and the rest), so `R$` and
`US$` are covered by their `$`.

**Why.** Both spellings are in use, often in the same company. The source has `R$`, a
no-break space and the amount, the quotation has no space, and it failed
(`month-end-pt-closing-12`, tuning half). The labelling guide lists the two as one
amount.

**Measured.** `python -m evaluation`, before and after: false alarms 5 → 4 of 94
(tuning 3 → 2 of 46, held-out unchanged at 2 of 48). Detection stayed at 72 of 96.

**Set aside.** Dropping the space before any number, or on both sides of the sign:
more than the example shows (entry 8). The sign itself stays compared, so `$ 50` is
not `€ 50`.

**Known limits.** A sign written after the amount (`50 €`), a currency written in
letters (`EUR 50`), a percent sign after a space (`70 %`) and an amount on the line
after its sign are still compared with their space.

## 31. A failed quotation is never accepted for being close enough

*2026-12-03*

**Decision.** Entries 20 to 30 each take away one difference that an example shows.
None of them accepts a quotation because its closest passage scores high. The score
(entry 11) stays what it was: help for whoever reads a failure.

**Set aside.** A second tier of matching, common in tools of this kind: a failed
quotation whose score is above a threshold is accepted, or marked as probably fine.

**Why.** The score counts characters that differ, and the changes that matter most
are the smallest ones. One command shows it:

```
python -m citation_verifier evaluation/cases/warehouse/summary.md --source evaluation/cases/warehouse/sources
```

A speed limit changed from 5 to 15 km/h scores 0.99. `always` replaced by `usually`
scores 0.92. A faithful sentence that the source breaks with a page footer scores
0.88. Any threshold that accepts the third accepts the first two. A rule says which
difference is ignored and why; a threshold only says how much.

## 32. What still fails on the set stays visible, with its count

*2026-12-03*

**Decision.** With entries 20 to 30 in place, `python -m evaluation` counts 4 false
alarms in the 94 faithful quotations the tool judged, 2 in each half. Before entry 20
it counted 27. Detection is 72 of 96; it was 73 (entry 26). The four that remain are
kept as limits, and no rule is written to bring the count to zero.

- *A note number glued to a word in plain text*: 1 (`warehouse-summary-07`, tuning).
  The source reads `test1`. Nothing in a text file tells a note number from the last
  character of a code such as `B2`. In HTML the tag does (entry 23).
- *A page header or footer in the middle of a sentence*: 2 (`warehouse-summary-16`,
  tuning; `warehouse-onboarding-07`, held-out). A line with the title and the page
  number stands between the two halves of the sentence. The file does not mark its
  pages, so a rule would have to drop lines for repeating, and a heading that repeats
  is text. Both examples come from one source file, which is one example of a layout,
  not two.
- *Zero cents left out*: 1 (`month-end-pt-audit-09`, held-out). `R$ 1.200` is quoted
  from `R$ 1.200,00`. The only example is in the half where rules are counted, not
  written (entry 16).

**Also counted, outside that rate.** 4 `fail`s on text in quotation marks that is not
a citation, 2 in each half: an example sentence, a headline the document proposes.
The tool checks whatever stands between the marks. It cannot know that nobody was
being quoted.

**Why.** A rule made for one example, or for one file, is a guess with a test that
cannot fail. The report keeps every one of these under "by probe", so the count that
a reader sees is the count that is left.

**How to see each step.** Every rule landed in its own commit, with
`evaluation/report.txt` saved again in it: `git log -p evaluation/report.txt` shows
the counts moving, one rule at a time.

## 33. A quotation that passes without its bracketed words is `bracketed`, not `ok`

*2026-12-03*

**Decision.** A quotation that passes only with the words it adds in square brackets
set aside (entry 28) gets a status of its own, `bracketed`. The summary counts it
apart from `ok`. The report lists it, with the words that were set aside and the
source that uses them:

```
python -m citation_verifier evaluation/cases/release/memo.md --source evaluation/cases/release/sources
```

```
  BRACKETED line 7: "The [overtime] alert does not block the schedule."
            found without [overtime], which evaluation/cases/release/sources/release-notes.md uses near the passage
```

The JSON carries the same words in `set_aside`. Like `stitched`, the status never
blocks a run, with or without `--strict` (entry 3).

**Why.** It is the one result in which the tool lets through words it did not find
where the quotation puts them. It checks where they come from, not what they do to
the sentence (entry 28): `[never]` passes when the source uses the word nearby. A
reviewer settles that with one look, and only if the report says where to look.
`stitched` already works this way (entry 10): the text is there, and something about
it is left to a person. Other tools that report results keep such an outcome apart
from a pass and from a failure. A test runner counts each outcome on its own
(`passed`, `failed`, `skipped`, `xfailed` in pytest). SARIF, the interchange format
for the results of analysis tools, has the kind `review` next to `pass` and `fail`.

**Measured.** `python -m evaluation`, before and after: of the 105 quotations
reported as `ok`, 2 are now `bracketed` (`release-memo-02`, tuning half;
`survey-newsletter-10`, held-out half). The key calls both faithful. Judged as the
key stays at 173 of 224 and detection at 72 of 96. False alarms stay at 4 of 94: that
rate counts a faithful quotation reported as `fail` or `stitched` (entry 18), and a
`bracketed` one passes. The report prints the 2 right under that rate. A reader who
counts every line the tool lists as an alarm reads 6 of 94.

**Set aside.**

- Keeping the status `ok` and adding a line for it. No other `ok` has a line: the
  report lists what a reviewer has to look at. An `OK` line there would read as a
  mistake, and the one-line summary would still count the quotation as any other
  `ok`.
- Recording it only in the JSON. Whoever reads the report would not see it.
- Counting it as a false alarm when the quotation is faithful. The tool says nothing
  wrong about it: the quotation passes, and what the line says is true.

**Trade-off accepted.** Every summary line carries one more count, zero for most
documents. A fair clarification costs the reviewer one line.

**Known limit.** The line lists every pair of brackets of the quotation, also one
whose words the source has in that very place: the quotation was read without any of
them.

---

## Deferred

Recorded so they are not rediscovered. Each one waits for a measured reason. Several
now have examples in `evaluation/`: its report counts them under "by probe".

- Fetching sources from URLs; PDF sources; encodings other than UTF-8.
- Reading the list of sources from the document itself.
- Internal citations (entry 4).
- Quotations that wrap across lines; single quotation marks, guillemets, marks that
  open low (`„…“`), block quotes.
- A page header or footer that interrupts a sentence, and zero cents left out of an
  amount (entry 32).
- Links that entry 20 does not read: reference-style (`[text][ref]`), with a bare word
  as the address, with the address in angle brackets. No example in `evaluation/` yet.
- Struck text in an HTML source (`<del>`, `<s>`), and in Markdown across a line break
  (entry 22). No example in `evaluation/` yet.
- A word divided at the end of a line where entry 24 does not join it: across an empty
  line or a page footer, or by a soft hyphen. No example in `evaluation/` yet.
- A currency sign after its amount, a currency written in letters, a percent sign
  after a space (entry 30). No example in `evaluation/` yet.
- A list bullet that is not a dash (`•`) left at the edge of a quotation, inside the
  marks (entry 25). No example in `evaluation/` yet.
- An option to ignore document lines that match a pattern (command lines, code).
- The line number of a match inside the source.
- A note number glued to a word where nothing says it is raised: in plain text, or in
  HTML outside `<sup>` (entry 23). A product code looks the same.
- Apostrophes inside a word (contractions, elisions) and thousands grouped by a space
  (entry 14).
- Word boundaries in writing systems without capital letters that do separate words
  with spaces (Arabic, Hebrew, Devanagari, Hangul).
