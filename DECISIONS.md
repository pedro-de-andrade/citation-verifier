# Decision log

What was chosen, what was set aside, and why — in the order the decisions were made.
Each entry is short on purpose: enough to defend the choice, not to retell the project.

This tool is a public rewrite of a checker first built inside a private knowledge-base
project. Lessons carried over from there are marked as such. Nothing measured there is
presented as a result of this repository.

**How to read it.** An entry says what was decided, what was set aside and why, and,
where it applies, its known limits and what `python -m evaluation` counted before and
after. When a later entry changes or completes an earlier one, the earlier one points
to it, in its text or in a line that begins "Added since".

- Entries 1 to 5: the scope of the first version.
- Entries 6 to 15: how a quotation is found, compared and reported, plus the license
  (13) and the name (15).
- Entries 16 to 19: how the tool is measured.
- Entries 20 to 30: one rule for each difference that raised false alarms on the
  labelled set.
- Entries 31 to 33: why no quotation passes for being close enough, what still fails,
  and the `bracketed` status.
- Entry 34: how the README is kept equal to what the commands print.
- Entry 35: how a verdict that the two labellings dispute is counted.
- Entry 36: a short fragment next to a long one is looked for too.
- Entry 37: what the second labelling said the set does not cover.
- Entry 38: words in square brackets next to an omission mark.
- Entries 39 to 44: how the tool is installed, on which versions of Python and on
  which systems its tests run on every change, and how the repository goes public.
- Entries 45 to 47: what a reading of the whole project found before it was
  published: how the repository was written and who labelled the set, behaviours
  that no page described, and behaviours that no test held.
- Entry 48: what a second reading, made apart from the first, found: another text
  checked in the same run counts as evidence, more quotations that pass or fail for a
  reason no page gave, and sentences that said too much.
- Entry 49: an HTML page that is not well formed is read the same way where an older
  release of Python would stop.
- Entry 50: the models are named, and what directing the work meant.
- Entries 51 to 53: what a run on real documents found before publishing: what is
  declared without a rule (51), a quotation that runs over a line break (52), and
  the command line on Windows (53).
- Entry 54: what the first run of the workflow found.
- Deferred, at the end: what is known and not done.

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

**Added since.** Entry 48: the safeguard leaves out the document itself and nothing
else. Another document checked in the same run, or any other text in a declared
folder, is read as a source. Entry 53: an argument that is a pattern, such as `*.md`,
stands for the paths it matches where no shell expanded it.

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

**Added since.** Entry 46: the file is read as text and nothing is rendered, so text
that a page hides from its reader is read like the rest. Entry 48: a text file in
another encoding is refused with the way out, which is to save it again as UTF-8.
Entry 49: a page that is not well formed, and what an older release of Python does
with it.

## 3. A failed quotation is reported by default and blocks only with `--strict`

*2026-12-02*

**Decision.** By default the tool reports and exits with code 0. With `--strict` it
exits with code 1 when at least one quotation fails. Code 2 means the command could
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

**Added since.** Entry 48: this holds while the other documents are not among the
sources. In a declared folder they are sources like the rest, and a quotation found
only in one of them is `ok`.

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

**Added since.** Entry 40: the package declares no dependency, and a test reads that.
The build tool that packs it is fetched for the install and does not stay. Entry 42:
a workflow is set to run the same tests on three systems and five versions of Python
at every push. It had not run when that entry was written. Entry 49: where two
releases of Python read the same HTML page differently and one of them stops, the
tool reads it as the other does.

## 7. Minimum length of 30 characters; false alarms are fixed in normalization

*2026-12-02*

**Decision.** A fragment shorter than 30 characters after normalization is counted as
`short` and not checked. `--min-length` changes the threshold for experiments.

**Why.** At that length a quoted string is a term or a label, not a citation: finding
it in the source proves nothing, and not finding it proves nothing either.

**Lesson carried over.** When a false alarm shows up, tune normalization. Never lower
the threshold to make an alarm go away.

**Added since.** Entry 10: a quotation is split at its omission marks, and each part
is a fragment. A quotation is `short` when none of its fragments has 30 characters.
Entry 36: once one fragment has them, every fragment is looked for, the short ones
too. Until then a short fragment next to a long one was skipped.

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

**Added since.** Entries 20 to 30, each from an example in `evaluation/`. Entry 48:
two things this list costs where the set has no example. A dash between two words is
compared, so a quotation that writes a comma in its place fails. A pair of brackets
is not, so a negative amount written in parentheses is compared as the amount.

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

**Added since.** Entry 52: a quotation left open at the end of a line goes on in the
next lines of its paragraph, and emphasis marks around two quotations no longer make
the words between them read as a quotation.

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

**Added since.** Entry 36: a fragment shorter than 30 characters is no longer skipped
when the quotation has one that is long enough. It must exist like the others.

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

**Added since.** Entry 31: the score helps a reviewer read a failure. It is never used
to accept a quotation. Entry 46: finding the closest passage takes time that grows
with the square of the length of the quotation.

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

**Added since.** Entry 23 leaves a raised note number out of an HTML source, and entry
32 counts the plain-text case that remains. Entry 24 keeps a word that a source divides
at the end of a line in one piece. Entry 29 does the same for the groups of a number
written with no mark between its thousands. Entry 46 records what the rule does not
hold together: a number and a sign next to it, such as the minus of `-5`. Entry 48
adds a compound typed with a dash in place of its hyphen, and takes the number
grouped by a space to the README. Entry 50 says how this rule was reached: the author
asked for the question to be researched before choosing. Entry 51 adds two false
alarms of the rule, found on real documents: a title shortened inside a word, and a
label glued to its code by a hyphen.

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

**Added since.** Entry 39: installing the package adds the command
`citation-verifier`, and `python -m citation_verifier` stays. The name was still free
on PyPI on 2026-12-03.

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
- The second labelling was made by a language model, not by a second person. Neither
  was the first: entry 45 says who wrote the set.
- Half of the documents are marked `held-out`: a rule is written against the other
  half and then counted on both. That half is not blind, since one author wrote both
  halves knowing the difficulties. It shows only that a rule written for one sentence
  also holds for another.

**Added since.** Entry 35: a verdict that the two labellings dispute is read against
the tool, whatever the adjudication decided. Two labels changed that way. Entry 45:
the set and its key were written by a language model, in a session directed by the
author of the repository, so both labellings come from a model.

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

**Added since.** Entry 35: the two quotations that this test had kept `faithful`
against the second labelling are `altered` in the key now.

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
is no false alarm. The report counts it apart, right under that rate. Entry 35: a
label that the two labellings dispute gets its least flattering reading too.

## 19. The report of the measurement is pinned in the repository

*2026-12-02*

**Decision.** `evaluation/report.txt` is what `python -m evaluation --save` writes. A
test fails when the command prints anything else.

**Why.** A change to the tool that moves a count shows up as a change to that file in
the same commit, so "measured before and after" is a diff anyone can read. The report
is plain ASCII, with no date, path or version in it: the same set gives the same bytes
on any machine.

**Added since.** Entry 34: the README shows parts of this report, and a test compares
them with what the command prints. Entry 35: the report now carries one date, the day
a label was changed after adjudication. It is read from
`evaluation/label_changes.csv`, not from the clock, so the same set still gives the
same bytes.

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

**Added since.** Entry 48: an exponent that stays is compared as one more digit of
the number, so `10` raised to `6` and `106` are compared alike.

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

**Added since.** Entry 46: this rule is about the dash that the quotation brings. A
quotation that begins right after the minus sign of the source, `5 degrees` against
`-5 degrees`, still passes.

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

**Added since.** Entry 38: a quotation that comes out `stitched` is read once more
without its bracketed words too, under the same two conditions. That is the case of a
bracketed word next to an omission mark, which entry 36 looks for as a fragment.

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

**Added since.** Entry 46: the README now lists the first of these limits, and says
which marks it covers. A slash and a hyphen between two digits are kept as they are
(entry 14).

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

**Added since.** Entry 35 changed two labels, and the bases with them: 4 false alarms
in 92 faithful quotations judged, and 72 of 98 wrong quotations detected. They are the
same four and the same 72. Entry 36 added two detections: 74 of 98.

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

**Added since.** Entry 50 says how this decision was reached: the first alternative
set aside above had already been approved, and the author stopped it.

## 34. The README shows what the commands print, and a test compares the two

*2026-12-03*

**Decision.** In `README.md` every count and every piece of output stands in a block
under the command that prints it. `tests/test_readme.py` reads the file, runs each of
those commands and compares:

- the lines shown must be lines the command prints, in the same order and next to each
  other; a line of three dots marks where lines were left out;
- a count written in the text (`4 of 94`, a percentage, a score) must stand in one of
  those blocks;
- every file the README links to and every entry it names must exist. The same goes
  for `evaluation/README.md`, which states no count at all: the report is the place
  for them.

The same test keeps one wording for what is said in more than one place. The meaning
of each status is written once, in `citation_verifier/verify.py`: the help text prints
it, and the README and `evaluation/README.md` repeat it word for word. The README
describes each option in the words of the help text. And the number a command hands
back when it ends is called its exit code everywhere, entry 3 included, so that
"status" names one thing: one of the six results of a quotation.

**Why.** The README is the page most readers stop at, and the one nothing checked. It
repeats counts of the pinned report (entry 19), and a copy goes stale the first time a
rule moves a count. With the test, such a change fails `python -m pytest` until the
README says the new count, in the same commit.

Running the examples of a document as tests is an old practice: `doctest`, in the
Python standard library, does it for Python sessions. This test does it for the
commands a reader types.

**Set aside.**

- Generating the blocks: marks in the README, and a tool that rewrites what stands
  between them. It needs one more tool and one more step to remember, and a check that
  the file was regenerated would still be needed. The test is that check, and it
  leaves the choice of which lines to show to whoever writes the page.
- A README with no counts, only a pointer to the report. A reader with two minutes
  would not see what was measured.
- A table of results made for the README. No command prints it, so nothing could
  compare it.
- Pasting the help page whole. Its layout changes with the version of Python and the
  width of the terminal, so the test compares its sentences, not its lines.

**Known limits.**

- The test compares what is shown, not what is said about it: a right count in a wrong
  sentence passes, and so does a number written as a word.
- The counts from before the rules come from the history
  (`git show 3d5d41b:evaluation/report.txt`). In a copy with no history, such as a
  downloaded archive or a shallow clone, that one block is skipped, and the test run
  counts it as skipped. If the history is ever rewritten, the commit gets another name
  and the test fails until the README names it.
- What the README says without a count, such as what the tool does not read, is
  covered by the tests of the tool and by the labelled set, not by this test.

**Added since.** Entry 43: on a build server the block that comes from the history is
not skipped. The test fails there until the whole history is fetched. The same test
file now compares the README with `pyproject.toml` and with the workflow too.

## 35. A verdict the two labellings dispute is read against the tool

*2026-12-03*

**Decision.** Where the two labellings differ, `evaluation/adjudication.csv` still
records both verdicts, a decision and its reason (entry 16). That decision is made by
the author of the set, who wrote the first labelling, so it does not close a dispute
that it settles for the first labelling. When the two verdicts would count the tool
differently, the key takes the one under which the tool is wrong, and
`evaluation/label_changes.csv` records the change. A test reads `adjudication.csv` and
fails when a disputed quotation counts as judged right, unless it would under both
verdicts.

Two labels changed from `faithful` to `altered`: `release-support-21` (held-out half)
and `month-end-pt-closing-14` (tuning half). Each is a quotation with a marked
omission, which the tool reports as `ok`. In the first the omission takes away "After
that date,". In the second it takes away a second requirement and a time limit.

**Why.** The two labellings differed on three quotations, all of one kind: a marked
omission that the second labelling read as hiding a condition. The author of the set
followed the second labelling once and kept the first labelling twice, by a test for
omissions that was written after the dispute was known (entry 17). Both of those
rulings also made the tool right. A reader cannot tell a careful ruling from a
convenient one, and should not have to. Entry 18 reads each rate on the base least
favourable to the tool. This entry reads a disputed label the same way.

Standards for systematic reviews ask for two people working independently and for a
way of resolving their disagreements that is defined in advance (Cochrane, MECIR
standard C46). Here the test that settled the disagreements was written after they
were known, by one of the two sides.

**Measured.** `python -m evaluation`, before and after: detection 72 of 96 → 72 of 98
(tuning 37 of 49 → 37 of 50, held-out 35 of 47 → 35 of 48). False alarms 4 of 94 →
4 of 92. Judged as the key 173 → 171 of 224. The tool says what it said before: two
quotations that it passes are counted among the wrong ones now.

**Set aside.**

- Leaving the two labels as decided, with the note of entry 17. The dispute would stay
  visible, and the first count a reader meets would be the one that favours the tool.
- A new ruling by the author of the set. It is the author's own labelling that is
  disputed.
- A third labelling by another language model. Entry 16 already lists as a limit that
  the second labelling is not a second person, and a third pass would add one more
  reading of the same kind.
- Printing every rate twice, once for each reading. The report would carry two sets of
  counts for two quotations, and the favourable one would still come first.

**Trade-off accepted.** For a disputed quotation the key no longer says what one
reader concluded. It says what the less favourable of two readers concluded. And this
is the one rule of the set that looks at what the tool said, which the labelling guide
otherwise keeps away from a reviewer. It can lower a count of the tool and never raise
one.

**Known limits.**

- The counts of the first run (commit `3d5d41b`, shown in the README) were made with
  the labels of that day. Their bases are 96 wrong quotations and 94 faithful ones
  that the tool judged. Today's are 98 and 92.
- The labelling guide lets a marked omission leave out "one more requirement", and
  `month-end-pt-closing-14` can be read that way. The key calls it `altered` all the
  same: the reading is disputed, and that is enough.
- If a later rule changes what the tool says about a disputed quotation, the test
  fails until that label is read again.

**Added since.** Entry 45: "the author of the set" is a language model at work in a
session directed by the author of the repository. The dispute this entry settles is
between two models (entry 50).

## 36. Once a quotation is long enough to judge, every fragment of it has to be found

*2026-12-03*

**Decision.** A quotation is judged when one of its fragments has 30 characters or
more (entry 7). Until now only the fragments of that length were looked for, and a
shorter one next to them was skipped. Now every fragment of such a quotation is looked
for, in the order quoted, whatever its length. A quotation with no fragment of 30
characters is `short`, as before. The JSON no longer has `fragments_skipped`: nothing
is skipped.

```
python -m citation_verifier evaluation/cases/warehouse/summary.md --source evaluation/cases/warehouse/sources
```

```
  FAIL      line 27: "Pallets are stacked no higher than three levels ... except on Fridays"  [1 of 2 fragments missing]
            not found: except on fridays
            closest:   none (no run of three words from it appears in the sources)
```

**Why.** The limit of 30 characters is about a quoted string that stands alone. It
may be a term or a label, and then "not finding it proves nothing" (entry 7). A short
fragment of a longer quotation is no term: it is part of what the quotation says the
source says. Finding it still proves little. Not finding it in any source proves that
the quotation holds words the sources do not have.

The set had three quotations with a skipped fragment. The key calls all three altered,
and the tool passed all three. In two of them the short fragment is invented:
`... except on Fridays` (`warehouse-summary-13`, tuning half) and
`... and a larger sample` (`survey-newsletter-16`, held-out half).

There is a standard that works the same way. A link to a passage of a web page may
give its first and its last words (`#:~:text=start,end`). The specification sets no
shortest length for either, and when the last words are not found after the first
ones there is no match at all (URL Fragment Text Directives, a draft published by the
WICG, a community group of the W3C).

**Measured.** `python -m evaluation`, before and after: detection 72 of 98 → 74 of 98
(tuning 37 of 50 → 38 of 50, held-out 35 of 48 → 36 of 48). False alarms stay at
4 of 92. Judged as the key 171 → 173 of 224. Two quotations changed, both from `ok` to
`fail`.

**Set aside.**

- A second, lower limit for a fragment next to a long one, such as 10 characters. On
  the set it counts the same. It would let `... 60 days` pass where the source says
  30, and the set gives no measured reason for any particular number.
- A status of its own for a quotation that passes with a fragment nobody looked for,
  in the way of `bracketed` (entry 33). That status exists because the tool has
  nothing to compare an added word with. A short fragment it can look for.
- Showing the skipped fragment in the report and leaving the status as it was. The
  quotation would still pass.

**Known limits.**

- A short fragment is found by chance more easily than a long one. It passes when a
  source has those words anywhere after the fragment that comes before it.
- Words of whoever quotes now fail the quotation when they stand inside the marks next
  to an omission mark: `... etc.`, or a pronoun put in front, as in
  `They ... are booked through the travel desk`. The labelling guide calls a word
  added without a mark `altered`, so the tool says what the key would say. The remedy
  is to move the word out of the marks.
- A word in square brackets that stands alone next to an omission mark is looked for
  like any other fragment: `[They] ... are booked` fails when no source has the word,
  as the same brackets do without an omission mark (entry 28). When a source has the
  word only after the passage, the quotation was `stitched`, also where entry 28 would
  have let it pass as `bracketed`. Since entry 38 it is read once more without the
  word, and is `bracketed` when the source uses it near the passage.
- An omission mark that hides a "not" or a condition still passes
  (`release-support-03`): every fragment of that quotation is in the source.
- The set has no faithful quotation with a short fragment, so it cannot count a false
  alarm of this rule. The tests hold four faithful shapes, and they pass.
- The rule was written knowing both quotations, one in each half. What it adds on the
  held-out half was not found blind (entry 16).

## 37. What the second labelling said the set does not cover

*2026-12-03*

**Decision.** The second labelling (entry 16) came back with more than verdicts: a
list of seven kinds of wrong quotation that the set has no example of. The set stays
as it is. Each kind has one example in the tests, written for them, and the list is
kept here in two groups.

The tool reports these as `fail`:

- text that the source shows struck out, quoted as if it were current (entry 22);
- a unit changed with its number kept (`40 kg` quoted as `40 lb`), and a date with
  its day and month swapped, or written out;
- a translation presented as a quotation.

These pass. The quoted words are in the source, and what is wrong lies outside them:

- a footnote quoted as if it were the main text;
- a faithful quotation inside a sentence that says the opposite of the source;
- the words of one person given to another person of the same source;
- a faithful quotation next to the wrong section or page number.

`tests/test_outside_the_set.py` holds the examples, and `tests/test_false_alarms.py`
the one for struck text.

**Why.** The key of the set was closed before the tool ran on it (entry 16). An
example added now would be written by someone who already knows what the tool says
about it, and its count would describe the tool, not test it. A test is the place for
a behaviour that is known: it says what the tool does, and fails on the day that
changes.

The second group is not a list of defects. The tool states that the quoted words are
in a source, in that order. It does not state who said them, in what part of the
source, or what the sentence around them makes of them, and the README says so under
"It does not".

**Set aside.**

- Adding the examples to the set, for the reason above.
- Leaving the list in working notes. The second labelling is part of how the key was
  checked, and what it found missing belongs next to what it found.

**Known limits.**

- A date written out fails also when it is the same date. The key calls a numeral
  written out `altered` (entry 17), and `03/04/2026` does not say which of its numbers
  is the day.
- A translated quotation fails however faithful it is. Nothing in the tool reads two
  languages.
- Seeing the second group would take another kind of check: reading the sentence
  around the quotation, or saying where in the source the words stand. The second one
  is in the list below, as the line number of a match.

**Added since.** Entry 46: a reading of the whole project added a third list, of
quotations that pass because of a sign or a mark next to a number. The same test file
holds them.

## 38. A stitched quotation is read again without its bracketed words, like a failed one

*2026-12-03*

**Decision.** A quotation that comes out `stitched` and adds words in square brackets
is read once more without them, as a failed one already was (entry 28). The two
conditions are the ones of that entry. What stands outside the brackets is in one
source, in the order quoted. And that source uses every bracketed word within 300
characters of the passage. The quotation is then `bracketed` (entry 33). When either
condition fails, it stays `stitched`.

**Why.** Since entry 36 every fragment of a quotation is looked for. A bracketed word
followed by an omission mark is a fragment of its own, so it was looked for as if it
were text of the source, and the answer depended on where the source happens to have
the word. Take a source that says `it leaves the north gate every twenty minutes`
and names the shuttle only in the sentence after:

- `[The shuttle] leaves the north gate every twenty minutes` was `bracketed`. Read as
  text it fails, and entry 28 reads it again.
- `[The shuttle] ... leaves the north gate every twenty minutes` was `stitched`. Read
  as text, both fragments are in the source, the first one after the second, and
  nothing read it again.

One clarification of one passage got two different lines. The `stitched` line sent
the reviewer after the order of the fragments, when the question is the added word.
It also counted against the tool: a faithful quotation reported as `stitched` is a
false alarm (entry 18).

Brackets mark the words of whoever quotes. The labelling guide reads them that way:
they leave a quotation `faithful` as long as they do not change what the passage
says, and its `stitched` is about pieces that are literally in the sources. The
conditions of entry 28 say when the tool may set such words aside. They do not
depend on which way the quotation failed to pass as written.

**Measured.** `python -m evaluation` prints the same report. No quotation of the set
has added words and an omission mark together, and its 8 `stitched` quotations stay
`stitched`. `tests/test_added_words.py` holds the two quotations above and the cases
around them: the word too far from the passage (`stitched`), the word in no source
(`fail`), and fragments that stand in another order, or in two sources, also without
the brackets (`stitched`).

By the way the rates are counted (entry 18), the rule cannot move detection, which
counts `fail` only. For a faithful quotation it can only turn a false alarm into a
`bracketed`.

**Set aside.**

- Leaving it as a known limit of entry 36. The tool would keep two answers for one
  clarification, decided by the position of a word that the quotation does not claim
  to quote.
- Reading every quotation without its bracketed words first, also one that passes as
  written. On the set it counts the same. It would list for a reviewer a quotation
  whose bracketed words the source has in that very place. Today that one is `ok`,
  and a test holds it.

**Known limits.**

- The limits of entry 28 stand. The check is about where an added word comes from,
  not about what it does to the sentence.
  `[Never] ... leaves the north gate every twenty minutes` is `bracketed` when the
  source uses the word near the passage, as the same brackets are with no omission
  mark. Before this entry it was `stitched`. Both lines call a reviewer, and neither
  blocks a run.
- A bracketed word that the source has before the passage is still found as a
  fragment, at any distance, and the quotation is `ok` with nothing listed. The same
  word without brackets is found the same way (entry 36).
- A bracketed word that the source uses only farther away after the passage, or that
  only another source has, leaves the quotation `stitched`. The same brackets with no
  omission mark make it a `fail` (entry 28). Both are listed.

## 39. The tool installs from its repository with one command, and PyPI comes second

*2026-12-03*

**Decision.** The package installs straight from its repository on GitHub, with the
one command the README gives (`python -m pip install git+https://…`). The install adds
a command, `citation-verifier`, the name of entry 15. `python -m citation_verifier`
stays, installed or from a clone. Each of the two is called by its own name in its
usage line, its example and its error messages. Publishing on PyPI is the next step
and not part of this one: it waits until the repository is public and the workflow of
entry 42 has passed there.

**Set aside.** PyPI first, or both at once. A clone as the only way to run the tool.

**Why.** Installing from the repository asks for no account and no key, and it is
enough for one command. PyPI is not set aside for good: it is where a reader looks for
a tool of this kind, and the similar tools that were looked at are all installed from
there. It comes second for two reasons. A version number on PyPI is used once: what
goes up as 0.1.0 cannot be replaced, so it goes up after the versions of Python it
promises have been run (entry 41). And PyPI can take an upload from a workflow of the
repository itself, with no password or token stored anywhere, which it calls trusted
publishing. That is set up against a repository that already exists.

**How it was checked.** The package was built and installed in an empty environment,
outside the repository. There the installed command and `python -m citation_verifier`
printed the same bytes for the quickstart, and the command ended with exit codes 0, 1
and 2 where entry 3 says it should. `tests/test_install.py` repeats the comparison
wherever the package is installed, and the workflow installs it in every job
(entry 43).

**Known limits.**

- The command needs `git` and a connection: `pip` clones the repository, and fetches
  the build tool of entry 40.
- `pip` refuses to install outside a virtual environment where the system manages its
  own Python, as recent Debian and Ubuntu do. On Windows the folder it writes commands
  to is often not on the PATH; it was not on the machine this was written on. `pipx`
  and `uv` take the same address and handle both, and the README says so.
  `python -m citation_verifier` does not depend on the PATH.
- It installs the latest commit of the main branch, not a numbered release.
- `citation-verifier` was free on PyPI on 2026-12-03, in the three spellings that PyPI
  treats as one name. A name there is not reserved before the first upload. Until then
  `pip install citation-verifier` finds nothing, and the README says that it is not
  the way to get the tool.

## 40. The package holds the tool alone, and one small build tool packs it

*2026-12-03*

**Decision.** `pyproject.toml` declares the package. An install puts in place the
folder `citation_verifier/` and the command, and nothing else of the repository: not
`evaluation/`, not `tests/`, not `examples/`. The package declares no dependency
(entry 6). Its version is written once, in `citation_verifier/__init__.py`, and its
description is the first sentence of the help text. It is built by flit-core.

**Set aside.** setuptools. hatchling. Shipping the examples or the labelled set inside
the package.

**Why.** To install from a repository, `pip` first builds the package, with a build
tool it fetches for the occasion. flit-core is the smallest one that does the job: a
single package with no dependencies of its own, published by the same group as `pip`
(the Python Packaging Authority), and made for this layout, one folder of Python next
to `pyproject.toml`. It packs that folder and no other, so keeping the rest out needs
no list of exclusions that could go stale. setuptools is the best known. In a
repository with several folders at its root it has to be told which one is the
package, and a local build leaves folders behind. hatchling brings five more packages
with it.

The examples and the labelled set are how the repository shows the tool and measures
it. Whoever installs the tool wants the command. `python -m evaluation` runs from a
clone, where its files are.

**Measured.** An empty environment lists `pip` alone. After the install it lists
`pip` and `citation-verifier`: the build tool goes into a temporary folder and is gone
when the install ends. The rehearsal of entry 39 was made twice, first with setuptools,
which was already on the machine, then with flit-core. Both installed the same modules
and nothing else of the repository.

**How it is checked.** `tests/test_install.py` reads `pyproject.toml` on every run:
one command, no dependency, the version in one place, the description in the words of
the help. Where the package is installed, it also reads what was installed: the
modules of `citation_verifier/`, each with the same text as in the repository, what
`pip` records about the install, the command, and nothing else.

**Known limits.**

- What a source archive of the package holds is not settled. Installing from the
  repository builds none. Publishing on PyPI will (entry 39).
- flit-core is fetched at every install, in its newest release below version 5. A
  release that breaks the build would show in the workflow, which builds the package
  in every job, at the next push.
- The tests about the installed package run only where it is installed (entry 43).

## 41. Python 3.11 to 3.15: the versions still maintained, each of them run

*2026-12-03*

**Decision.** The package installs on Python 3.11 or later, and the workflow runs the
tests on 3.11, 3.12, 3.13, 3.14 and 3.15. Those are the versions the Python core team
maintained on the day of this entry: 3.10 had reached its end of life on 2026-10-01.
The README names the versions the workflow runs, and a test compares the README, the
workflow and `pyproject.toml` (entry 43).

**Set aside.** Going back to 3.10 or 3.9. Promising 3.14 and later only, the version
the tool was written on.

**Why.** A promise about a version is worth what was run on it, so the list is the
list the workflow runs. What goes on it follows one rule: the versions that still get
fixes. An older one gets no security fix from anybody, and each version on the list
is three more jobs to keep passing (entry 42). Stopping at 3.14 would turn away most
machines for no reason anyone measured: a reading of the code found no syntax and no
part of the standard library that is newer than 3.8. A reading is not a run, which is
also why 3.8 to 3.10 are not promised. The similar tools that were looked at ask for
3.9, 3.10 or 3.11.

**Known limits.**

- When this entry was written, the tests had run on one combination: Python 3.14 on
  Windows, the only version on the machine. The README states what the workflow runs,
  not what it found. What it found is on the page of the workflow, run by run.
- "Python 3.11" is not one program. Once a version gets security fixes only,
  python.org stops publishing installers for it. The Windows and macOS machines of
  GitHub Actions then stay on its last installer, while the Linux machines get every
  later release: on that day 3.11.9 against 3.11.18, and 3.12.10 against 3.12.16. The
  HTML parser of the standard library, which reads the HTML sources (entry 2), changed
  in releases of 3.11 that came after 3.11.9.
- The list moves once a year, when a version comes out and another reaches its end of
  life. Nothing reminds anybody: the test checks that the three files agree, not that
  they are up to date.

**Added since.** Entry 49: what that change of the HTML parser means for a page that
is not well formed, read in the source of the older releases, and how the tool reads
such a page the same way on them. Entry 54: the first run of the workflow, and the
release of Python that each system ran.

## 42. The tests run on every push and pull request, on three systems

*2026-12-03*

**Decision.** `.github/workflows/tests.yml` runs on every push and every pull
request. It has one job for each combination of the five versions of entry 41 with
Linux, Windows and macOS: fifteen jobs. Each one fetches the whole history, installs
the package with `pip` as a reader would, installs pytest and runs `python -m pytest`.
A job that fails does not cancel the others. The jobs can read the repository and
write nothing. No file fixes how lines end: each system checks the files out its own
way.

**Why.** The tool promises the same result for the same input (entry 6). The systems
differ in exactly what a tool that reads text depends on: how a line ends, how a path
is written, which encoding is the default, in what order a folder lists its files.
The tool was written on Windows, and no reader's machine can be assumed to be like
that one.

Every version runs on every system because of the second limit of entry 41: one
version of Python is a different release on different systems. A smaller grid would
leave out the combinations where the standard library differs most.

By default git checks text files out with Windows line endings on Windows and with
Unix line endings elsewhere. A tool that reads documents has to read both, so the
workflow leaves that difference in place, and every run reads the same files both
ways.

The whole history is fetched because the README shows a report as it was at an
earlier commit (entry 34), and a default checkout brings the last commit only.

**Measured.** On the machine this was written on, every test passes in a fresh clone
with Windows line endings and in one with Unix line endings. In a clone with the last
commit only, one test cannot run: it is skipped there, and it fails where `CI` is set
(entry 43).

**Set aside.**

- Linux only: the cheapest, and it would not run the system the tool was written on.
- Every version on Linux, and only the oldest and the newest on the other two. Those
  two systems are where the older releases are (entry 41).
- A `.gitattributes` file that gives every checkout the same line endings. The tests
  would then read one kind only.
- Pinning each action to a commit, not to a major version (`actions/checkout@v7`).
  A pin protects a workflow that holds a secret or can write. This one holds none and
  can only read, and both actions are published by GitHub. The price of a pin is that
  somebody has to move it by hand.
- A step that runs the measurement. The tests already fail when `python -m evaluation`
  prints anything else than the pinned report (entry 19).

**Known limits.**

- The workflow had not run when this entry was written. It runs on GitHub, and the
  repository was not there yet. Its first run is the test of this entry.
- It runs when something is pushed. A new release of Python or of pytest that breaks
  a test shows up at the next push, not before.
- Linux here is Ubuntu, and the macOS machines are Apple silicon. An Intel Mac and
  another distribution are not run.
- On a public repository these jobs cost nothing. On a private one they draw on the
  compute included in the account.

**Added since.** Entry 54: the first run of the workflow, and two jobs that GitHub
never started.

## 43. On a build server a test that cannot run fails, and the README is compared with the workflow

*2026-12-03*

**Decision.** Two kinds of test need more than the files of the repository. The one
that compares a block of the README with a report from an earlier commit needs the
history. The ones about the installed package need the package installed. On a
reader's machine such a test is skipped when that is missing, and says why. Where the
environment variable `CI` is set, as a build server sets it, the test fails.

The test file that compares the README with what the commands print (entry 34) now
compares it with two more files:

- the address in the install command is the one `pyproject.toml` declares;
- the command the README shows is the one the package installs, written as the help
  writes it, and the function behind it is the one the tests call;
- the versions of Python and the systems the README names are the ones the workflow
  runs, and the oldest version is the one `pyproject.toml` asks for;
- the two commands the workflow runs are the ones the README gives.

**Why.** A skipped test shows as passed. In a workflow, on the day somebody drops the
line that fetches the history or the step that installs the package, every job would
stay green and check less. Failing there makes those two lines of the workflow
something a test holds.

The README says what the workflow runs, and a sentence like that goes stale in
silence: a version is added to the workflow, and the page still lists the old ones.
Entry 34 closed that gap for the counts. This closes it for the install command, the
versions and the systems.

**Set aside.**

- A test that looks in the workflow for the line that fetches the history. It would
  check how the workflow is spelled, not whether the history is there.
- An option of the test command that forbids skipping. One more thing to remember to
  type, where `CI` is already set.
- Running the install command of the README in a test. It needs the network, and the
  repository on GitHub. The workflow runs the same install from its own checkout.

**Known limits.**

- The workflow is read as text, with a pattern: the standard library reads no YAML.
  The two lists of the grid have to stay on one line each, and a comment in the
  workflow says so.
- No test runs the install command itself. What is covered is its address, and the
  same install made from a checkout.
- A copy installed in editable mode is the repository itself. The tests about the
  installed package skip it, or fail on a build server.
- On a reader's machine the limit of entry 34 stands: a copy with no history skips
  that one block.

## 44. The repository goes up private, and public after the first full run

*2026-12-03*

**Decision.** The first push goes to a private repository. It is made public when the
workflow has passed on all fifteen combinations of entry 42.

**Set aside.** Public from the first push. Installing the other versions of Python on
the machine the tool was written on, to run them there first.

**Why.** The README names five versions of Python and three systems. Before the
workflow runs, the tests have been seen to pass on one of the fifteen combinations
(entry 41). With the repository private, nobody reads that list before the run that
backs it. If a combination fails, it is fixed, or the list of entry 41 gets shorter,
before the page has a reader. Other versions installed on one machine would cover
Windows only, and the workflow has to run in any case.

**Known limits.** While the repository is private, the install command of the README
works only for whoever has access to it, and the jobs draw on the compute included in
the account (entry 42).

**Added since.** Entry 54: the first run, and what was taken as a pass on all fifteen
combinations.

## 45. The README says how the repository was written, and who labelled the set

*2026-12-03*

**Decision.** The README says that the repository was written with an AI coding
assistant, in working sessions directed by its author: the code, the tests, the
sample texts, the pages and this log. The author set the scope, chose among the
alternatives that the assistant put forward with a recommendation, and asked for each
commit.

The pages about the measurement say the same of the labelled set. Its documents, its
sources and its key were written in one of those sessions: "the author of the set",
in entries 16 and 35, is a language model at work in it. The second labelling was
made by a second model, in a run of its own, which was given only the guide, the
documents, the sources and the list of quotations. The quotations on which the two
labellings agree are the agreement of two models. The author has not labelled the
set, and no other person has.

**Why.** Entry 16 said that the second labelling "was made by a language model, not by
a second person". Next to that sentence the author of the set reads as a person, and
the agreement as a person checked by a model. It is less than that. Two models can
share a blind spot that a person does not have, and a reader who weighs the counts
has to know which of the two it is.

How the code was written is a fact of the same kind, and the author decided to state
it. A tool that checks text written by AI will be read by people who ask who wrote
the tool. They would find part of the answer in the repository anyway: its ignore
file lists the working files of an AI assistant, and its history, up to this entry,
is two days long. The author would rather tell them than have them find it.

**Set aside.**

- Leaving both unsaid, for the reason above.
- Naming the assistant and its model. The name would go stale with the next version,
  and what a reader needs is how the work was divided: who wrote, and who decided.
- Waiting for a person to label the set before publishing. It is what the set lacks,
  and it is on the list at the end. Until then the counts can be read for what they
  are, as long as the page says what they are.

**Known limits.**

- Both labellings come from language models. Their agreement shows that the labelling
  guide can be applied the same way twice. It does not show that a person would apply
  it that way.
- No test can check this entry. It is the author's own account of the work: the
  author read it before it was published, and answers for it.

**Added since.** Entry 50: the README names the two models after all, and says what
directing the work meant by what the author did. The sentences of this entry that
speak for the author were written again then. "Two runs of a model" became "two
models": the second labelling was made by another model, not by another run of the
same one.

## 46. What a reading of the whole project found: three kinds of quotation that pass, and a slow one

*2026-12-03*

**Decision.** Before the repository was published, the whole of it was read again and
probed with texts written for that: quotations copied and altered at random, input
that is not well formed, large files, and defects planted in the code one at a time
(entry 47). Four of the findings are behaviours of the tool that no page described.
None of them gets a rule now. Each one is written down, here and in the README, and
the first three have examples in the tests.

- **A sign next to the number at the edge of a quotation.** A quotation that begins
  right after a sign, or ends right before one, has its words in the source:
  `5 degrees` passes against `-5 degrees`, `$250` against `-$250`, `1,200.00` against
  `1,200.00-`, and a number against the same number followed by a percent sign. The
  same holds after `+`, `<` and `~`. Inside a quotation the sign is compared, and a
  quotation that adds a minus sign fails (entry 25).
- **One mark between two digits read as another.** A point, a comma, a colon, a
  semicolon, an apostrophe and a space between two digits are compared alike: `1.5`
  passes against `1:5`, and `1.000 mg` against `1,000 mg`. Entry 29 lists this as a
  limit of its own rule; the README did not.
- **Text that an HTML page hides from its reader.** A block with the `hidden`
  attribute, one hidden by a style, and the content of `<noscript>` and `<template>`
  are read like the rest of the page. Comments, scripts, style sheets and the text of
  attributes are not read.
- **A very long quotation that fails.** Finding the closest passage (entry 11) ends
  with a comparison character by character, which gives the score. The time of that
  comparison grows with the square of the length of the quotation.

**Why.** Each of these changes what a reader may take `ok` to mean, or how long the
command takes, and none was on a page.

The first is the mirror of entry 25. That entry keeps a dash that touches a number,
because dropping it "would let a changed sign pass", and so it covers the quotation
that adds a sign. The quotation that leaves the sign of the source out, by beginning
right after it, was not covered, and nobody had written that down.

None gets a rule now because a rule changes what passes. In this log a rule comes
from an example of the labelled set, with what `python -m evaluation` counts before
and after (entries 20 to 30). The set is closed (entry 16) and has no example of
these, so a rule written today would be measured on nothing. They are on the list at
the end, next to the second batch of the set that would measure them.

**Set aside.**

- A rule for the sign: counting a sign as part of the number it touches, the way
  entry 14 counts the marks inside a number. It would have to tell a minus sign from
  a dash between two clauses, which the compared text writes the same way. It would
  also have to say whether a currency sign and a percent sign belong to the number:
  `tests/test_whole_words.py` has kept `15` from `15%` and `250` from `US$250` as
  cuts between words since entry 14.
- Leaving out what a page marks as hidden. The `hidden` attribute can be read from
  the tag. A style sheet or a script that hides text cannot, without rendering the
  page, and a rule that sees one and not the other would promise more than it does.
- A bound on that time: above some length, the closest passage printed without its
  score, since the score is the slow step. The standard library does as much with the
  same comparison: `unittest` shows no differences between two texts when one of them
  has more than 65,536 characters. It would change what the report prints for such a
  failure, and a quotation of that size takes a line of thousands of words between
  two quotation marks. It waits on the list at the end.

**How it was checked.** `tests/test_outside_the_set.py` keeps eight quotations that
pass by a sign at their edge, the same sign compared inside a quotation, and three
quotations that pass by a mark between two digits. `tests/test_sources.py` keeps what
is read from a page and what is not. The time was taken once, on the machine the tool
was written on, by a script that is not in the repository: about a second for a
failed quotation of a thousand words, half a minute for five thousand, eight minutes
for twenty thousand. Nearly all of it went into the comparison that gives the score.

**Known limits.**

- The list is what one reading found. It does not show that nothing else passes.
- No test holds that time. The tests that give a long input five seconds each guard
  a step that was made to read its input once. This step is slow by the nature of the
  comparison.

**Added since.** Entry 48: a second reading found more, and one exception to the
first item. A negative amount written in parentheses is compared as the amount,
inside a quotation as at its edge.

## 47. Defects are planted in the code to find what no test holds

*2026-12-03*

**Decision.** In the same reading (entry 46) the code of the tool was changed in one
place at a time: a comparison turned around, a number raised by one, a condition
negated. The tests ran after each change. A change that no test notices marks a
behaviour that nothing holds. Those were read one by one, and the ones that change
what a user sees got a test:

- a number of six or nine digits with no mark is grouped in threes from the right
  (entry 29);
- the command stops with a usage error when no source is given;
- the report is written as UTF-8 where the system would write another encoding, as
  text and as JSON;
- the closest passage (entry 11): the place with most runs of words in common is
  among the few that are compared, a quotation that agrees with the source only at
  its end is lined up from there, the last words of a source are looked at, and the
  score of a long passage counts every character;
- two exact lines: the lowest minimum length is 1, and a raised number is a note mark
  after a word of three letters and an exponent after one of two (entry 23);
- the word that a quotation cut is shown whole next to it, however many letters were
  cut (entry 14);
- a quotation mark with no partner is listed where it is the first character of its
  line, which is what a quotation that goes on to the next line leaves (entry 9).

One message changed on the way. A document that does not exist was reported in the
words of the operating system (`No such file or directory`), and a source that does
not exist in the words of the tool (`no such file or folder`). The first now reads
`no such file`: a document is a file, never a folder.

**Why.** A test says what the tool does where somebody thought to ask. Planting a
defect asks from the other side: which line could be wrong while every test passes.
The practice is known as mutation testing. It found what reading the tests had not:
the vote that ranks the candidates for the closest passage could be counted
backwards, and nothing failed.

**Set aside.**

- A test for every change that went unnoticed. Most of the rest change nothing a user
  sees: the width of the help text, a constant that bounds a search, a marker used
  inside the normalization.
- Keeping the script in the repository and running it in the workflow. It rewrites
  the code of the tool and runs the whole suite hundreds of times. The tools made for
  this are third-party packages, and the tests need pytest and nothing else.

**Measured.** `python -m evaluation` prints the same report: no rule changed. The
planted defects were counted by a script that is not in the repository. Of 390, the
tests noticed 330 before the tests of this entry and 347 after. The 43 that remain
were read one by one. Most change nothing: a search that reaches the same answer by a
longer way, votes that are all counted from another number, a marker used inside the
normalization. Three change how the help text and the JSON are laid out. The rest
move a limit where no example sits, such as a quotation of exactly 100 characters or
the distance within which an added word counts as near, or take an input built for
the purpose: a tie between two passages, a closing tag that was never opened.

**Known limits.**

- One defect at a time, of a few simple kinds. Two that cancel each other, or a
  behaviour that is missing altogether, are not found this way.
- The counts above cannot be run again from the repository.

**Added since.** Entry 52: a quotation that goes on to the next line is read now. A
mark with no partner at the head of a line is still listed, and a test still holds
it. Entry 53: a report sent to a file by Windows PowerShell 5.1 does not stay UTF-8,
whatever the tool writes.

## 48. A second reading: another checked text counts as evidence, and what else no page said

*2026-12-03*

**Decision.** After entry 47 the author asked for the whole project to be read once
more, by a reader that had not seen the work being done: a new session of the same
AI assistant, with no part in writing the repository. It changed no file, formed its
findings before it read the notes of the first reading, and probed the tool with
texts of its own. What it found that the tool does and no page said is
written down here and in the README, with an example of each in the tests. None of it
gets a rule now.

- **Another text in a declared folder is a source.** A folder stands for every
  supported file inside it (entry 1), and the safeguard of that entry leaves out one
  file: the document being checked. Another document checked in the same run, a
  draft, an older copy are evidence like the rest. Two summaries that carry the same
  invented sentence are both `ok` when the folder that holds them is the source, and
  `--strict` exits with code 0. Entry 4 reads as if a quotation taken from another
  document of a collection were reported as not found. It is reported as found,
  whenever that document is among the sources.
- **A negative amount written in parentheses.** `(3,400.00)` and `3,400.00` are
  compared alike, whichever of the two the source has: brackets are punctuation
  (entry 8), and on a statement of accounts they are the sign. Entry 46 says that
  inside a quotation a sign is compared. That holds for a sign that is a character,
  not for one written as a pair of brackets.
- **A number grouped by a space, cut at the space.** `payment above 25` passes against
  `payment above 25 000 euros`. Entry 14 lists it as a limit; the README did not.
- **Smaller ones that pass.** An exponent is compared as one more digit, typed as a
  raised character or set in `<sup>` (entry 23): `10` raised to `6` and `106` are
  alike. A unit that changes by a capital letter alone, `mW` and `MW`, is one unit
  once case is ignored. An asterisk between two digits is dropped as emphasis, so
  `2*3` passes as `23`. A compound typed with a dash in place of its hyphen can be
  cut after the dash, because a dash never joins two words (entry 14).
- **Faithful quotations that fail.** The labelling guide calls a quotation faithful
  when it changes punctuation, a list marker, formatting or spacing. The tool fails
  some of those. A dash of the source quoted as a comma, or left out: a dash between
  two words is compared like a hyphen (entry 8). Two items of a list quoted as one
  passage: the marker or the number of the second item stands in the middle. A
  passage that runs over a line of a block quote and takes in its mark. What Markdown
  writes for itself where no rule reads it: a backslash before a character, an
  entity, a `<br>` tag. A unit glued to a number that the source sets apart.

Sentences that said more than was true were corrected on the way:

- the README counted "punctuation" among the differences that never fail a faithful
  quotation. It now says sentence punctuation and the style of a dash, and that a
  dash itself is compared;
- "three more kinds of quotation pass and should not" read as a closed list;
- the second labelling "reached the verdict of the key". What the report counts is
  agreement with the first labelling, and the key has changed since (entry 35);
- `python -m citation_verifier` was said to run "wherever the package is installed".
  With `pipx` and `uv tool` only the command is on hand;
- entry 45 called the history of the repository "a few days long". It was two days
  long.

One message changed on the way. A file that is not UTF-8 is now refused with the way
out for a text file in another encoding, which is to save it again as UTF-8.

The reading also asked what an older release of Python does with an HTML page that is
not well formed. Entry 49 has the answer.

**Why.** Each of these changes what a reader may take `ok` or `fail` to mean, and
none was on a page.

The first is the one a user is most likely to meet. The plain way to check a batch of
drafts is to keep them in one folder with their sources and to name that folder as
the source. Every invented sentence that two drafts share then passes, and the report
gives no sign of it: a passage that is `ok` is only counted. `--json` names the file
each passage was found in, and that is where it shows.

None gets a rule now, for the reason entry 46 gives: a rule changes what passes, and
the set has no example to measure it on. The first is more than a rule. Whether the
documents of one run may serve as sources for each other is a question about what a
declared source is (entry 1), and a collection whose documents quote each other
(entry 4) wants the opposite answer.

The reading was made apart from the first because whoever wrote a project reads it
with the same blind spots. This reader was a model too, so the distance is that of a
separate session, not of a second person (entry 45).

**Set aside.**

- Leaving the documents of a run out of each other's sources, or printing which files
  were read as sources. Both change what the command does or prints. They wait on the
  list at the end, for a decision of their own.
- A rule for brackets around a number. It would have to tell a negative amount from a
  number in brackets for any other reason: a year, the number of an item, an aside.
- A rule for each form of Markdown, and one for the dash. Each is small, and each
  would be written today and measured on nothing. Reading a dash between two clauses
  as punctuation would also have to tell it from the hyphen of a compound, which the
  compared text writes the same way (entry 46).

**How it was checked.** `tests/test_outside_the_set.py` keeps an amount in
parentheses quoted both ways, next to the same amount with a minus sign, which fails;
the cut at four kinds of space; the four smaller ones; nine faithful quotations that
fail, and four ways the same sources are quoted and pass. `tests/test_cli.py` keeps
the two summaries: against the policy alone both fail and `--strict` exits with code
1, and against their folder both pass, each found in the other. `python -m evaluation`
prints the same report: no rule changed.

**Known limits.**

- Like the list of entry 46, this is what one reading found. The reader was a
  language model, as the writer was (entry 45).
- None of these has an example in `evaluation/`, so no count says how often a real
  text meets them.

## 49. A page that an older release of Python stops at is read as a newer one reads it

*2026-12-03*

**Decision.** The standard library reads the HTML sources (entry 2), and its releases
do not take a page that is not well formed the same way. At a section it does not
know, such as `<![x]>`, the reader of Python 3.11.9 and of 3.12.10 stops with an
error of its own. The reader of 3.14 skips the section as a comment that ends at the
next `>`, which is what the HTML standard says to do. The tool now does that on every
release: where the older reader raises its error, the tool skips the section the way
the newer one does and goes on. Any other error of that kind from the reader becomes
one line in the words of the tool, with exit code 2, like any file that cannot be
read (entry 3).

**Why.** On those two releases such a page ended the command in a traceback. They are
not old machines: entry 41 names them as what the Windows and macOS machines of the
workflow run for 3.11 and 3.12. The same page was read without a word on 3.14. The
tool promises the same result for the same input (entry 6), and a traceback is not a
result.

The second reading (entry 48) raised the question, and a test that reads such pages
was written to put it to every combination of the workflow. Before any run, the
source of the two releases gave the answer, so the tool was changed first.

**Set aside.**

- Only the one line, with the page refused. Beautiful Soup, a widely used HTML
  library for Python, does that with the same error of the standard reader. The same
  file would then be read on one release and refused on another.
- Waiting for the first run of the workflow to show the failure (entry 44). The
  source of the two releases left little to find out, and the run would have come out
  red for a reason already known.
- Making the releases agree on every mark of a page. They differ in more than this
  one, and closing every such gap would mean writing a reader of HTML, which entry 2
  leaves to the standard library.

**How it was checked.** Read and simulated, not run: the machine this was written on
has Python 3.14 only. In the source of 3.11.9 and of 3.12.10, every `<![` goes to a
step that raises an error when the section has a keyword it does not know, or none.
`tests/test_sources.py` sends three such pages down that step on whatever release
runs the tests, and expects the text on both sides of the section. It also gives the
reader six pages that are not well formed, the way a file brings them, and it makes
the reader fail in order to read the one line. `tests/test_cli.py` checks that the
command then exits with code 2 and prints that line alone. `python -m evaluation`
prints the same report.

**Known limits.**

- The two releases have not read these pages yet. The first run of the workflow is
  the first time they do (entry 44).
- One kind of mark is covered. Elsewhere two releases may still turn the same page
  into different text (entry 41).
- The tool reaches past the documented part of the standard library here: it replaces
  one step of the reader and calls another, and the documentation names neither. A
  later release may rename them. The step would then never be called, which is
  already the case on 3.14.
- The one line gives the reason in the words of the standard library.

**Added since.** Entry 54: the two releases have read these pages now, on Windows and
on macOS, and the tests passed.

## 50. The models are named, and the README says what directing the work meant

*2026-12-03*

**Decision.** The README names the model the repository was written with, Claude
Fable 5.2, and the model that made the second labelling, Claude Opus 5.5. Next to the
names it says in two sentences what the author's part was. This entry holds what
those sentences rest on, act by act. The author:

- set the scope (entries 1 to 5), and settled what the first commit and the first
  push waited for: the license (entry 13), the name (entry 15) and how the origin of
  the tool is told;
- held the work to three rules: every count in the README is printed by a command a
  reader can run (entry 34), every decision is written here with what was set aside,
  and nothing is committed before the author asks for it;
- chose among alternatives that came with a recommendation. Most recommendations were
  taken as they came. Some were sent back:
  - where a quotation may begin and end (entry 14) was put to the author as a
    decision. Before choosing, the author asked how similar projects treat it and
    whether a settled answer exists;
  - twelve rules were recommended against the false alarms of the first measurement.
    The author asked whether each was the best answer for its kind of false alarm.
    Five stayed as they were, six changed form and one was dropped (entries 20 to
    30);
  - a quotation that passes without its bracketed words was going to keep the status
    `ok`, with a note on its line of the report. The author had approved that, and
    then stopped it: the report then gave a line to three statuses only, and `ok` was
    not one of them. The proposal was looked at again and did not hold. Of three
    alternatives the author chose a status of its own (entry 33);
- asked for the reviews: two before the first commit, the second one not to lean on
  the first, and two before publishing (entries 46 and 48);
- asked for the tool to be run on real documents before the first push, and decided
  what to do with each thing the run found (entries 51 to 53);
- asked for each commit.

The sentences of entry 45 that speak for the author were written again in the same
pass, and the author read them before they were published.

**Why.** Entry 45 set the names aside because a name "would go stale with the next
version". It does not. It says which model was used, on the date of the entry, and a
reader needs it to weigh two things. The review of entry 48 was made by the model
that wrote the repository, in a new session. The second labelling was made by
another model. Entry 45 called the two labellings "two runs of a model", which was
less exact than what happened, and that sentence is corrected.

"Directed by its author" told a reader little: directing can mean approving whatever
comes. The first wording of entry 45, "took the decisions recorded here", said too
much: most entries reached the author as a recommendation. What can be said exactly
is what the author did, and where each act left a mark in the tool.

**Set aside.**

- A looser wording for the writing, such as "with the help of". It leaves open who
  wrote, and the first question it invites is which part of the code is the author's.
- An adverb for the directing, such as "carefully". An adverb cannot be checked, and
  an entry can be read.
- Telling only of the recommendations that were sent back. Most were taken as they
  came, and a page that left that out would say more than what happened.
- Naming the model in every sentence that mentions the assistant. Once on each page
  is enough.
- Telling all of the list above in the README. A first draft did, in three
  paragraphs. The author found it too long next to the two sentences it replaced, so
  the README says it in two and the list stays here.

**How it was checked.** The records of the working sessions are kept outside the
repository. Read for this entry, they show that the sessions that wrote the code, the
tests, the texts and the pages, and the session that reviewed them, ran Claude Fable
5.2, and that the one task that made the second labelling ran Claude Opus 5.5. The
requests of the author named above are in the same records, each with its date, and
so is the count of the twelve rules. One request is not: the run on real documents
was asked for in a session of the project the tool comes from, and what is on record
here is the report of that session.

**Known limits.**

- A reader cannot check this entry: those records are not published. Like entry 45,
  it is the author's account, and the author answers for it.
- Both models come from the same maker. Two models can share a blind spot, and so can
  two sessions of one (entries 45 and 48).
- The names date the statement. They say what was used in December 2026, not what a
  later change to the repository will be written with.

## 51. A run on real documents: what it confirmed, and what is declared without a rule

*2026-12-03*

**Decision.** Before the first push the author asked for the tool to be run on real
documents: 178 texts of the private knowledge-base project it comes from, written by
AI agents, checked against the pages they quote. The run was made in a session of
that project, on a copy of this repository, and its report came here with six
findings. Each one was reproduced here, on texts written for that, before anything
was decided. Nothing of those documents is in this repository, and no finding is
kept in their words.

Four findings are answered in entries of their own. A quotation that runs over a line
break was not read, and the words between two quotations set in emphasis were read as
a third one: entry 52 changes both. On Windows a pattern such as `*.md` reached the
tool as it was typed, and a report sent to a file by Windows PowerShell 5.1 lost its
accents: entry 53 changes the first and gives the way around the second.

The other two findings get no rule. They are three behaviours, written in the README
under "Limits", with an example of each in the tests:

- **A string in quotation marks inside code is read as a quotation.** A value in a
  command or in a query quotes no source. Long enough to be judged, it is a `fail`,
  whether the code is a span in a sentence or a block of its own.
- **A title shortened inside a word fails.** A long title cut the way a screen cuts
  it, `... of the rea...`, ends inside a word. Entry 14 refuses that, whatever
  follows the cut.
- **A label glued to its code by a hyphen is one word.** `RF-Refunds` is held together
  like `non-refundable` (entry 14), so a quotation that begins at `Refunds` fails.

**Why.** The labelled set was written for this project, by the model that wrote the
tool (entry 45). Real documents are what the set cannot be: texts that nobody wrote
with the tool in mind. They were at hand in one place only, the project the tool
comes from, and they cannot be published. So the run is told here as context, and
what it found is kept as examples written for this repository.

Code gets no rule yet, though one is at hand. Markdown marks its code, so the
quotation marks inside a fenced block or a code span could be left unread. Vale, a
linter for prose, skips both by default. But a citation is sometimes set as code, and
skipped it would pass unread, faithful or invented. And a code span inside a
quotation has to stay part of it. The set has no example of any of the three, so the
rule would be written today and measured on nothing, which is the reason entry 46
gives for the kinds it lists.

The two false alarms are entry 14 doing what it says. A fragment that may end inside
a word when an omission mark follows would let `must not exceed 18...` pass against
`must not exceed 180 euros`. And nothing in `RF-Refunds` tells a code and its label
from the two halves of a compound.

**Set aside.**

- A rule that skips code, written now. It waits on the list at the end, with what it
  has to keep reading.
- Letting a fragment end inside a word before an omission mark, or reading the hyphen
  between a code and its label as a space (above).
- The counts of the run in the README. No command of this repository prints them
  (entry 34).

**How it was checked.** `tests/test_outside_the_set.py` keeps a value in a command
that is read and fails in a code span, in a fenced block and in an indented one, and
a short one that is only counted; a citation set as code, faithful and invented, and
a code span inside a quotation; the title cut inside a word, with either omission
mark, next to the same title cut between two words; and the label quoted without its
code, with it, and from a line with spaces around the hyphen. No rule changed for
these three, so the report of `python -m evaluation` does not move for them.

**Context from the run.** Measured on the private documents by the session that ran
it, not by a command of this repository, and not a result of it. All 178 runs ended
without an error. Of the quotations that the predecessor accepts, the tool accepted
more than 99 in 100, and none of those it refuses. Most of what it did not accept
was quotations that are not literal, which the predecessor let through, or
conventions of that project that this tool leaves out on purpose (entry 8). The rest
were the two false alarms above. About one `fail` line in six was a string inside a
code span. The same pages, read as HTML and as text already cleaned by another
converter, gave the same verdicts.

**Known limits.**

- One collection of documents, from one project. What it did not hold, it could not
  show: it had almost no fenced block, and the example of one in the tests was
  written from the rule, not from a case.
- The run was made by a language model, in a session of another project. Its counts
  were not made again here, since the documents are not in this repository. What was
  made again here is each behaviour, on new texts.
- None of the three behaviours has an example in `evaluation/`.

## 52. A quotation left open at the end of a line goes on in its paragraph

*2026-12-03*

**Decision.** A quotation whose opening mark is the last mark of its line goes on in
the next lines of the same paragraph, up to the mark that closes it. It is read as
one quotation, its lines joined by a space, and reported once, at the line where it
opens.

- **Where it stops.** At the end of the paragraph: an empty line, a heading, an item
  of a list, a row of a table, a code fence, a rule. And after 15 lines, a number
  that `citation-verifier --help` prints. A quotation still open there is not read,
  and its mark is an `artifact`, as before.
- **What the next line brings before its text** is not part of the quotation:
  indentation, and the mark of a block quote.
- **Where a straight mark may open a quotation.** At the head of a line, after a
  space or after an opening bracket. Glued to a word or to a number it closes a
  quotation, or it is an inch sign, and its line is read as it was before. The same
  test tells the mark that closes the open quotation from the mark that opens the
  next one. In that second case the first is left as an `artifact` and the second is
  read.
- **Emphasis marks around a quotation are not text.** Entry 9 sets aside a pair of
  marks whose content reads like the words between two quotations, by its first and
  its last character. In `*"..."*, and *"..."*` those two characters were asterisks,
  so the words in the middle were judged, and failed. Asterisks and underscores at
  the two ends are now left out before the question is asked.

**Why.** Entry 9 read one line at a time, and the list at the end kept this limit
until there was a measured reason. The run of entry 51 brought it. Those documents
are wrapped at a fixed width, and there close to one quotation in four, among those
long enough to judge, ran over a line break. None was read. Each left two `artifact`
lines, and an invented one did not stop a strict run, which is the one thing the tool
is asked to do (entry 3). A sentence in the README could not make up for that.

In Markdown a line break inside a paragraph is a space to the reader (CommonMark
calls it a soft line break), so joining the lines by a space reads the paragraph the
way it is shown.

The emphasis marks were found in the same place. Read line by line, the mark that
closed a quotation from the line above and the mark that opened the next one stood
alone on their line and paired, with the asterisks between them. Joining the lines
removes most of those pairs. The rule is still needed where the pairing shifts on
one line, after an inch sign for instance, and where a quotation is left open.

**Set aside.**

- Joining whatever follows an open mark, up to the next mark. It was tried first. An
  inch sign on the line before a quotation then took the quotation with it: the real
  one was no longer read, and an altered one passed unnoticed.
- Telling a closing mark from an opening one by whether the text before it reads
  like the words between two quotations. It was tried second, and it failed for a
  quotation set in emphasis.
- No bound on the number of lines. A mark that never closes would then take the rest
  of a long paragraph with it, and every quotation in it.
- Reading the document with a Markdown parser to know where a paragraph ends. That is
  a third-party package (entry 6), and a document may be plain text.
- Keeping the limit and saying it louder: more weight in the README, and a line of
  the report that says the quotation may go on. A strict run would still pass.

**Measured.** `python -m evaluation`, before and after: detection 74 of 98 → 76 of 98
(tuning 38 of 50 → 39 of 50, held-out 36 of 48 → 37 of 48). False alarms stay at 4,
on a base that grew: 4 of 92 → 4 of 95 (tuning 2 of 45 → 2 of 47, held-out 2 of 47 →
2 of 48). Not judged 31 → 26 of 224, all of the change in `artifact`, 8 → 3. Judged as
the key 173 → 178 of 224. Five quotations changed, all of the probe "quotation wraps
across lines": three faithful ones from `artifact` to `ok`, and two altered ones from
`artifact` to `fail`. The lines the tool reports as `artifact` on the set went from
14 to 5.

In the set every such quotation runs over two lines. The bound of 15 lines is the one
the run of entry 51 was tried with, and tests hold it, not the set.

**How it was checked.** `tests/test_extract.py` holds the rule from both sides: a
quotation over two lines and over several, in straight and in curly marks, in a block
quote, in a list item, indented, with Windows line endings; each way a paragraph
ends; the bound, one line under it and one line over; an inch sign on the line
before a quotation, which is read as before; two marks glued to numbers on two lines;
a mark that opens the next quotation; emphasis around a quotation that goes on, and
around the words between two; a quoted asterisk, which stays a quotation.
`tests/test_evaluation.py` checks that such a quotation takes the status the tool
gave it, and that one left open counts as an artifact. `tests/test_cli.py` checks
that an invented quotation over two lines stops a strict run, and
`tests/test_readme.py` that the README gives the bound in the words of the help.

Defects were then planted in the new lines, one at a time, as in entry 47, by a
script that is not in the repository. Of 34, the tests noticed 29. Each of the other
five got a test: a pair of marks with nothing between them over two lines, an opening
mark right after a bracket, a line with more than one lone mark, a lone mark before a
quotation on its line, and a code fence written with tildes. With those, the tests
notice all 34. The counts cannot be run again from the repository.

**Known limits.**

- A straight mark glued to what comes before it does not open a quotation that goes
  on: after a colon or a dash with no space, a quotation left open at the end of its
  line is an `artifact`. On one line it is read as before.
- A closing mark at the head of a line, or after a space, is taken for an opening
  one. The quotation it was meant to close is left as an `artifact`.
- A line of the quotation that looks like the start of a block ends it: one that
  begins with a hyphen and a space, or with a number and a full stop.
- Two lone marks that are no pair are read as one quotation when the first stands
  where a quotation may open and the second within 15 lines of the same paragraph:
  `a 5 " tablet`, with a space before the mark, and `a 7" tablet` further down.
- Longer than 15 lines, or across an empty line, a quotation is not read.
- A line with more than one lone mark opens nothing, and neither does a lone mark
  that stands before a quotation on its line. So a curly quotation that holds
  straight marks is read on one line (entry 9) and not when it runs over two: the
  pair inside is read alone, and the curly marks are artifacts.
- A backslash that ends a line, which Markdown reads as a line break, stays in the
  quotation as text (entry 48).
- A string that runs over a line break inside a block of code is read too
  (entry 51).

## 53. A pattern is expanded by the tool where the shell leaves it as typed

*2026-12-03*

**Decision.** An argument that has `*`, `?` or `[` in it and names no file or folder
is read as a pattern, among the documents and among the sources. It stands for the
paths it matches, sorted by path, and each of them is then read as if it had been
typed:

- `*` and `?` match inside one name, `[...]` one character of a set, and `**` any
  number of folders. A name that starts with a dot is matched only by a pattern that
  writes the dot, in keeping with entry 1: hidden names are tooling.
- Among the sources a pattern may match folders, and each is read as a folder given
  by name. Among the documents a folder that matches stops the run, as a folder
  given by name does.
- A pattern that matches nothing stops the run with one line and exit code 2
  (entry 3).
- An argument that names a file or a folder is never read as a pattern, whatever
  characters it has.

The README also says what Windows PowerShell 5.1 does to a report sent to a file with
`>`, and gives two ways around it. The tool does not change for that.

**Why.** A shell of Linux or macOS expands `*.md` before the program starts.
PowerShell and the command prompt of Windows hand it to a program like this one as it
was typed: "By default, wildcards aren't expanded in command-line arguments", says
the documentation of the C runtime of Microsoft. The run of entry 51 was made on
Windows, where `*.md` ended the command in the words of the operating system,
`Invalid argument`. Whoever had a folder of documents there named them one by one.
Windows is one of the three systems the tests run on (entry 42).

Each match is read as if it had been typed so that one command line means the same
on every system: the tool does what the shell would have done, and nothing more. For
the same reason a folder among the matches of a document pattern is not skipped. A
shell would have passed it on, and a checker that skips quietly leaves its reader
unsure of what was checked.

The report is written as UTF-8 on every system (entry 47). Windows PowerShell 5.1
does not pass the bytes on. With `>` it decodes what a program writes by the encoding
of the console, and writes the file again in an encoding of its own. A console in
another code page, which is what Windows starts one with, damages every accented
letter on the way. Nothing the tool writes to its output can prevent that: the damage
is done after the tool has finished its part.

**Set aside.**

- An option that writes the report to a file, `--output FILE`. No shell would then
  stand between the tool and the file, and it is the one complete answer. It is also
  one more option to describe and to test, for one shell that has a way around in one
  line. It waits on the list at the end.
- Expanding only on Windows. Two of the three systems would then never run the code,
  and a pattern written in quotation marks would still fail there.
- Skipping what is not a file among the matches of a document pattern, or keeping
  only the supported kinds of file. Both make a pattern mean something a shell does
  not, and both skip quietly.
- Leaving it to the user. PowerShell can expand a pattern itself, with
  `(Get-ChildItem *.md)` in the place of the argument. It works, and nobody guesses it
  from an error that says `Invalid argument`.

**How it was checked.** `tests/test_cli.py` gives the command a pattern unexpanded,
on every system: two documents by `*.md` in sorted order, `?`, a set, `**`, a hidden
name; a folder among the matches, which stops the run among the documents and is read
as a folder among the sources; a pattern that matches nothing, in one line with exit
code 2. `tests/test_sources.py` holds the same for the sources, a file with brackets
in its name that is taken as it is, and the first limit below. `python -m evaluation`
prints the same report: no verdict depends on this. Of ten defects planted in the
new lines, as in entry 47, the tests noticed eight. A test was added for the order of
the matches where the system lists them in another order, and an existing one now
holds a pattern made by a question mark alone. With those, the tests notice all ten.

The redirect was run on the machine this was written on, in Windows PowerShell 5.1,
with the Portuguese example. With the console in code page 850, `>` wrote the accents
damaged. Through `cmd /c` the file held what the tool wrote, as UTF-8. With the
console set to UTF-8 the letters were right, in a file that PowerShell wrote as
UTF-16. The documentation of PowerShell says that from version 7.4 on it passes the
bytes of a program on when its output is sent to a file. That was read, not run.

**Known limits.**

- Once an argument is a pattern, all of it is: brackets in the name of a folder are
  read as a set. `drafts [old]/*.md` matches nothing, and the way around is to write
  the opening bracket as a set of its own, `drafts [[]old]/*.md`.
- Where a shell expands the pattern first, the tool gets the list of the shell: its
  order, and its reading of `**`, which some shells take for `*`.
- A pattern among the documents that also matches a source makes that source a
  document of the run. With one source, the run stops there: that file has no source
  left but itself (entry 1). Documents and sources in folders of their own avoid it,
  as they avoid the case of entry 48.
- Names are matched the way the system compares them: without regard to case on
  Windows, with it on Linux.
- The ways around the redirect were run on one machine. With the second one the file
  is not UTF-8, and a program that reads the JSON from it has to be told.

## 54. The first run of the workflow: fifteen combinations pass, two at a second attempt

*2026-12-03*

**Decision.** The first push went to a private repository (entry 44), and the workflow
of entry 42 ran for the first time, on commit `ec1655f`. What it found is written down
here, once: three entries were waiting for it (41, 42 and 49), and entry 44 hangs a
decision on it. The README still says what the workflow runs, not what it found
(entry 41).

Thirteen of the fifteen jobs ran, and passed. The other two, Python 3.14 and 3.15 on
macOS, were never started: GitHub found no machine for them, gave up after fifteen
minutes and marked the whole run as failed. The author ran those two again from the
page of the run, on the same commit, and both passed. That is taken as the full run
entry 44 asks for: every combination has run the tests of one commit, and passed. A
job that was never started counts as neither a pass nor a failure of the tool.

**Why.** Entry 44 is there so that nobody reads the list of versions and systems
before a run backs it. Thirteen jobs do not back fifteen names, however likely the
other two were to pass: Python 3.14 and 3.15 had passed on Linux and on Windows, and
macOS had passed on the three older versions. A promise about a version is worth what
was run on it (entry 41).

Running the two again changes nothing in the repository. GitHub runs them on the
commit of the first attempt, and leaves the jobs that passed as they are.

**Set aside.**

- Counting thirteen as enough, or taking the two names off the list of entry 41.
- A commit pushed only to start another run. It would add a commit that says nothing.
- Letting a macOS job fail without failing the run, or asking for another kind of
  macOS machine. Either changes the workflow because of one quarter of an hour, and
  the first would hide a real failure on that system.

**Measured.** Read in the log of each job, on the page of the workflow. No command of
this repository prints these counts.

- Every job ends with `515 passed`, and none skips a test: `CI` is set and the package
  is installed, so the tests of entry 43 run. All fifteen ran pytest 9.2.0.
- Linux ran Python 3.11.18, 3.12.16, 3.13.18, 3.14.10 and 3.15.2. Windows and macOS
  ran 3.11.9, 3.12.10, 3.13.17, 3.14.10 and 3.15.2. For the two oldest versions that
  is the gap entry 41 describes.
- Python 3.11.9 and 3.12.10 are the releases of entry 49. On Windows and on macOS they
  read the pages that are not well formed, for the first time, and the tests passed.
  Until this run that had been read in their source and simulated.
- The two jobs that were never started show no step and no log, only the message "The
  job was not acquired by Runner of type hosted even after multiple attempts". Every
  macOS job of the run carried a notice about longer waits for lack of machines. At
  the second attempt the two took less than a minute.

**Known limits.**

- It is one run of one commit. What a later run finds is on the page of the workflow
  (entry 41), and this entry does not follow it. Pushing this entry starts a run that
  it cannot report.
- GitHub deletes the log of a run after 90 days, unless the setting is changed. What
  each job printed can be read there only until then.
- A run can be red for a reason that is not in the repository, as this one was. Only
  the page of the run tells a job that failed from a job that was never started.
- The logs were read by the AI assistant, on the page of the workflow (entry 50). The
  author started the second attempt.

---

## Deferred

Recorded so they are not rediscovered. Each one waits for a measured reason. Several
now have examples in `evaluation/`: its report counts them under "by probe".

- Fetching sources from URLs; PDF sources; encodings other than UTF-8.
- Reading the list of sources from the document itself.
- Internal citations (entry 4).
- Single quotation marks, guillemets, marks that open low (`„…“`), block quotes.
- What entry 52 does not join: a quotation of more than 15 lines or across an empty
  line, an opening mark glued to a colon or a dash, a closing mark at the head of its
  line. The set has no example of these.
- A quotation inside another quotation; a pair made of one straight and one curly
  mark; a lone straight mark before a quotation on its line, such as an inch sign
  (entry 9).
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
- Quotation marks inside code (entry 51). The rule at hand: not to read the marks
  inside a fenced block or a code span, as a linter for prose does, while a code span
  inside a quotation stays part of it. What it has to answer first: a citation set as
  code would no longer be read. The other way is an option to ignore the lines of a
  document that match a pattern. No example in `evaluation/` yet.
- A title shortened inside a word with an omission mark, and a label glued to its
  code by a hyphen (entries 14 and 51). No example in `evaluation/` yet.
- An option that writes the report to a file, `--output FILE`, so that no shell
  stands between the tool and the file (entry 53).
- A pattern next to brackets in the name of a folder (entry 53).
- The line number of a match inside the source.
- A note number glued to a word where nothing says it is raised: in plain text, or in
  HTML outside `<sup>` (entry 23). A product code looks the same.
- Apostrophes inside a word (contractions, elisions) and thousands grouped by a space
  (entry 14).
- Word boundaries in writing systems without capital letters that do separate words
  with spaces (Arabic, Hebrew, Devanagari, Hangul).
- A second batch of the labelled set for the kinds of quotation that entries 37, 46,
  48 and 51 list, written and labelled by someone who has not seen what the tool says
  about them.
- A labelling of the set by a person who has seen neither the key nor what the tool
  says (entry 45).
- A sign next to a number just outside a quotation: counting it as part of the
  number, as entry 14 does for the marks inside one (entry 46).
- Telling one mark between two digits from another, such as a ratio from a decimal
  (entries 29 and 46).
- Leaving out the text that an HTML source marks as hidden (entry 46).
- For a very long quotation that fails, the closest passage without its score, which
  is the slow step (entry 46).
- Whether the documents checked in one run may serve as sources for each other, and a
  report that says which files were read as sources (entries 1, 4 and 48).
- A negative amount written in parentheses (entry 48).
- An exponent compared as one more digit, a unit that differs by a capital letter
  alone, an asterisk between two digits (entry 48).
- A dash of the source quoted as a comma; two items of a list quoted as one passage;
  the mark of a block quote inside a passage; a backslash, an entity or a `<br>` tag
  in a Markdown source; a unit glued to its number (entry 48). No example in
  `evaluation/` yet.
- Publishing on PyPI under the same name, by trusted publishing from the repository,
  once it is public and the workflow passes (entry 39). With it: what a source archive
  of the package holds (entry 40), and numbered releases, so that an install can name
  a version and not the latest commit.
- Running the workflow on a schedule too, so that a new release of Python or of pytest
  that breaks a test shows up without a push (entry 42).
- A linter and a type checker, run by the workflow next to the tests. Both are
  third-party tools, and neither is part of the project yet.
