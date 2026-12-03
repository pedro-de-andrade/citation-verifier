# citation-verifier

**citation-verifier** checks that every quoted passage in a document exists, word for
word, in the sources it is checked against. It was made for text written by AI, and it
uses none. Plain text comparison: the same input always gives the same result.

A model that summarizes a document quotes it: sentences between quotation marks, which
tell the reader "these are the source's own words". Sometimes they are not. A number is
changed, a word is swapped, or the sentence was never in the source. Nobody finds out,
because reopening every source to compare is slow. It is also work a machine can do
exactly.

From a clone of this repository, with Python and nothing else installed:

```
python -m citation_verifier examples/quickstart/summary.md --source examples/quickstart/policy.md
```

```text
examples/quickstart/summary.md: 6 quoted passages (ok 3, bracketed 0, stitched 0, fail 2, short 1, artifact 0)
  FAIL      line 15: "claims above 5,000 euros also require approval from the finance director"
            not found: claims above 5 000 euros also require approval from the finance director
            closest:   claims above 2 000 euros also require approval from the finance director
                       score 0.98 in examples/quickstart/policy.md
  FAIL      line 19: "Business class is allowed on any flight when the traveler is a director."
            not found: business class is allowed on any flight when the traveler is a director
            closest:   none (no run of three words from it appears in the sources)
```

Six quoted passages: three are in the policy, one is too short to check, and two are
not there. One changed 2,000 to 5,000; the other has nothing close to it in the source.
Under each failure the tool prints both texts the way it compares them: lower case, no
punctuation, long numbers in groups of three digits. The score, from 0 to 1, says how
alike the two are. The summary and the policy are sample texts written for this
repository.

To have the tool as a command of its own, `citation-verifier`, see
[Installing it](#installing-it).

## What it does, and what it does not

It does:

- **Find the quotations.** Every stretch between double quotation marks, straight or
  curly. A quotation may run over a line break, inside one paragraph.
- **Look for each one in the sources you name.** Local files of plain text, Markdown or
  HTML, or a folder of them.
- **Compare words, not typesetting.** Case, accents, sentence punctuation, the style of
  a dash or of a quotation mark, Markdown emphasis, the address of a link, a footnote
  mark, the way a number is grouped: none of these makes a faithful quotation fail. A
  dash itself is compared, like a hyphen, and [Limits](#limits) says what that costs.
- **Refuse a cut inside a word or a number.** `approved claims` is not in
  `Unapproved claims`, and `exceed 18` is not in `exceed 180`. A number whose thousands
  are set apart by a space is the exception ([Limits](#limits)).
- **Follow omission marks.** A quotation with `...` is checked fragment by fragment, and
  passes only when one source has every fragment, long or short, in the order quoted.
- **Show a failure next to the closest passage of the sources**, with a score, so that
  a reviewer sees at a glance whether a word was changed or the sentence was invented.
- **Report by default, and block on request.** With `--strict` the command exits with
  code 1 when a quotation fails.

It does not:

- **Say that a quotation is fair, or that the sentence around it is true.** It states
  that the quoted words are in a source, in that order.
- **Check anything outside quotation marks.** A paraphrase is not a quotation.
- **Know which source the document names.** A quotation is looked for in every source
  it is given.
- **Know who said it, or where in the source it stands.** Words that the source gives
  to one person pass when the document gives them to another. So do a footnote quoted
  as the main text, and a faithful quotation next to the wrong section number.
- **Match a quotation with a source in another language.** A translated quotation
  fails, however faithful: the comparison is word for word.
- **Use a model, a similarity threshold or the network.** The reasons are
  [further down](#why-no-ai-and-why-no-threshold).
- **Read a PDF, a word-processor file or a URL.** Those have to be saved as text first.

[DECISIONS.md](DECISIONS.md) has an entry for each of these lines: what was chosen, what
was set aside and why.

## Measured

`evaluation/` holds a labelled set: sample documents that quote their sources, and an
answer key that says what a reviewer concludes about each quotation. The key was
committed before the tool was first run on the set.

```
python -m evaluation
```

```text
Labelled set: 5 cases, 10 documents, 12 sources, 224 quotations
Minimum length: 30 characters (the default of the tool)
...
RATES
  detection: wrong quotations (altered or fabricated) reported as fail
    76 of 98 (77.6%) of all wrong quotations
    76 of 89 (85.4%) of the wrong quotations the tool judged
  false alarms: faithful quotations reported as fail or stitched
    4 of 95 (4.2%) of the faithful quotations the tool judged
    4 of 109 (3.7%) of all faithful quotations
  bracketed: faithful quotations that pass once their bracketed words are set aside
    2 of 95 (2.1%) of the faithful quotations the tool judged
    no false alarm, since they pass; the tool still lists each one for a reviewer
  not judged: quotations left as short, artifact or unseen
    26 of 224 (11.6%) of all quotations: short 14, artifact 3, unseen 9
    9 of 98 (9.2%) of the wrong quotations, 14 of 109 (12.8%) of the faithful ones

BY PART
  the same rates, on the bases least favourable to the tool
                           tuning           held-out
  detection      39 of 50 (78.0%)   37 of 48 (77.1%)
  false alarms     2 of 47 (4.3%)     2 of 48 (4.2%)
  bracketed        1 of 47 (2.1%)     1 of 48 (2.1%)
  not judged    14 of 114 (12.3%)  12 of 110 (10.9%)
  as the key    90 of 114 (78.9%)  88 of 110 (80.0%)
...
SECOND LABELLING
  same verdict as the first labelling: 221 of 224 (98.7%)
  where they differed, first / second -> decided:
    faithful / altered -> altered   1
    faithful / altered -> faithful  2

LABELS CHANGED AFTER ADJUDICATION
  2026-12-03 2
```

How to read it:

- **The set is constructed, and a language model wrote it.** The documents, the sources
  and the key were written in one working session with an AI assistant, like the rest
  of this repository ([Where it comes from](#where-it-comes-from)). Whoever wrote them
  chose the difficulties that go in. The counts describe the tool on this set. They
  are not an estimate for other texts.
- **Three rates, three bases, no single figure.** A tool that skips what is hard looks
  accurate on the rest. So each rate is read first on the base least favourable to the
  tool: a wrong quotation the tool never judged counts as a miss, and false alarms are
  counted among the faithful quotations it did judge.
- **`bracketed` stands next to the false alarms.** Such a quotation passes, so it is no
  false alarm, and the tool still lists it for a reviewer. Whoever counts every listed
  line as an alarm adds the two counts.
- **Not judged is a count of its own.** It holds the quotations too short to check
  (`short`), the marks that did not pair (`artifact`) and the kinds of quotation the
  tool does not read (`unseen`).
- **Two halves.** Each case has one `tuning` document and one `held-out` document. A
  rule is written against the tuning documents and then counted on both. The held-out
  half is not blind, since both halves were written together, knowing the
  difficulties: it shows only that a rule written for one sentence also holds for
  another. The last line, `as the key`, counts the quotations on which the tool said
  what the answer key says.
- **Both labellings come from a language model.** A second model, Claude Opus 5.5,
  given only the labelling guide, the documents and the sources, labelled every
  quotation again, and reached the verdict of the first labelling on 221 of 224. That
  is the agreement of two models, not of two people. The author has not labelled the
  set, and no other person has: that labelling is on the list of what is not done, at
  the end of the decision log (entries 45 and 50).
- **A disputed label counts against the tool.** On the three quotations where the two
  labellings differ, the key takes the verdict under which the tool is wrong. On two
  of them the first ruling had kept the label of the key; those two labels were
  changed after the first run, and the report says so in its last lines (entry 35).

The first run on this set looked different:

```
git show 3d5d41b:evaluation/report.txt
```

```text
  detection: wrong quotations (altered or fabricated) reported as fail
    73 of 96 (76.0%) of all wrong quotations
...
  false alarms: faithful quotations reported as fail or stitched
    27 of 94 (28.7%) of the faithful quotations the tool judged
...
BY PART
  the same rates, on the bases least favourable to the tool
                           tuning           held-out
  detection      38 of 49 (77.6%)   35 of 47 (74.5%)
  false alarms   14 of 46 (30.4%)   13 of 48 (27.1%)
```

Rule by rule, false alarms went from 27 of 94 to 4 of 95, and detection from 73 of 96
to 76 of 98. On the held-out documents alone, false alarms went from 13 of 48 to
2 of 48. Each rule takes away one difference that an example of the set shows: the
address of a link, a footnote mark, a word divided at the end of a line. Each one
landed in its own commit, with the report saved again, and
`git log -p evaluation/report.txt` shows the counts moving one rule at a time.
Detection moved three times on the way. One detection that had been made by accident
was lost (entry 26 of the decision log). Two came when the tool began to look for
every fragment of a quotation, the short ones too (entry 36). Two more came when it
began to read a quotation that runs over a line break (entry 52).

The bases moved as well. The two disputed labels were changed after that first run:
two quotations that the tool passes left the faithful ones and joined the wrong ones
(entry 35). And more faithful quotations are judged since the ones that run over a
line break are read, which is why the base of the false alarms grew (entry 52).

[evaluation/README.md](evaluation/README.md) explains the files of the set, the columns
of the key, the second labelling that checked it and the outcomes. Entries 16 to 19 of
the decision log record why the set is built this way and what it cannot show.

## Limits

What still goes wrong, in four families. A probe is a difficulty that a quotation of
the set was built to test, and the report counts each one.

- **What it does not read.** Single quotation marks, guillemets, block quotes, a
  quotation inside another one, a pair made of one straight and one curly mark, and a
  quotation in straight marks that comes after a lone straight mark on its line (an
  inch sign, for example). A quotation may run over a line break, inside one paragraph
  and over 15 lines at most: a longer one is not read, and neither is one whose
  opening mark is glued to the word before it (entry 52). Some of these leave an
  `artifact` line in the report; the others leave nothing. A quoted string shorter than
  30 characters is counted as `short` and not checked: at that length it is usually a
  term or a label. The price is that a changed number in a short quotation is not
  judged: `30 kg alone`, where the source says `25 kg alone`.
- **What passes and should not.** A quotation that leaves whole words out at its edge:
  `visitor may operate a pallet truck` is literally in
  `No visitor may operate a pallet truck`. A cut at an apostrophe, where `can` is quoted
  from `can't`. An omission mark that hides a "not" or a condition. Two sentences
  joined by dropping the full stop between them. An accent that turns one word into
  another.
- **The false alarms that remain.** A note number glued to a word in plain text, a page
  header or footer in the middle of a sentence, and zero cents left out of an amount
  (entry 32).
- **What it cannot know.** Which source the document names: a quotation attributed to
  the wrong source passes. And whether the text between the marks is a citation at
  all: an example sentence in quotation marks fails.

These are the limits the labelled set counts. The set does not cover everything: the
second labelling came back with a list of kinds of wrong quotation that it has no
example of, such as a unit changed with its number kept, or the words of one person
given to another. The tests hold one example of each, and entry 37 says which of them
the tool reports and which it cannot see.

Before publishing, the author asked for a review of the whole project. It was read
again and probed with texts written for that. That reading found three more kinds of
quotation that pass and should not. No rule covers them yet, and the tests hold
examples of each (entry 46):

- **A sign next to the number at the edge of a quotation.** A quotation that begins
  right after a minus sign has its words in the source: `5 degrees` is literally in
  `-5 degrees`. So does one that ends right before the sign, as in a ledger that
  prints `1,200.00-`, or before a percent sign. Inside a quotation the sign is
  compared, and a quotation that adds a minus sign fails. A sign written as a pair of
  parentheses is the exception, further down.
- **One mark between two digits read as another.** `1.5` passes against `1:5`, and
  `1.000 mg` against `1,000 mg`. A point, a comma and a colon between two digits are
  compared alike, which is also what lets `10,000` and `10.000` be one number in any
  language.
- **Text that an HTML page hides from its reader.** A paragraph marked `hidden`, or
  hidden by a style, is read like the rest of the page: the file is read as text, and
  nothing is rendered. Comments, scripts and the text of attributes are not read.

The same reading found one thing that is slow and not wrong. Under a failed quotation
the tool prints the closest passage, and finding it takes time that grows with the
square of the length of the quotation. A failed quotation of a sentence or a paragraph
is explained at once. One as long as a whole document can take minutes, and it can
only come from a line of that length between two quotation marks.

Then the author asked for one more review, by a reader that had not seen the work
being done: a new session of the same assistant (Claude Fable 5.2), with no part in
writing the repository. That reading found more. No rule covers these either, and the
tests hold an example of each (entry 48):

- **Another text in a folder of sources counts as evidence.** A folder given as a
  source stands for every supported file in it. Of those, only the document being
  checked is left out: another document checked in the same run, a draft, an older
  copy are read as sources like the rest. Two summaries that carry the same invented
  sentence pass each other when the folder that holds them both is the source, and
  `--strict` exits with code 0. Keep the sources in a folder of their own, or name
  them one by one. `--json` says in which file each passage was found (`found_in`).
- **A negative amount written in parentheses.** `(3,400.00)` and `3,400.00` are
  compared alike, whichever of the two the source has: parentheses are punctuation.
  On a statement of accounts they are the sign.
- **A number grouped by a space, cut at the space.** `payment above 25` is literally in
  `payment above 25 000 euros`. Grouped by a comma or a point, the same number cannot
  be cut (entry 14).
- **Smaller ones.** An exponent is read as one more digit: `10⁶` and `106` are compared
  alike. So are `mW` and `MW`, a unit that changes by a capital letter alone, because
  case is not compared. An asterisk between two digits is taken for emphasis and
  dropped, so `2*3` passes as `23`. And a compound typed with a dash where its hyphen
  belongs, `non–refundable`, can be cut after the dash: only a hyphen holds a word
  together.
- **Faithful quotations that fail for the way their source is typeset.** A dash
  between two words is compared like a hyphen, so a quotation that writes a comma
  where the source has a dash, or leaves the dash out, fails. Two items of a list
  quoted as one passage fail: the marker or the number of the second item stands in
  the middle. So does a passage that takes in the mark of a block quote at the start
  of a line. Marks of Markdown that no rule covers are compared as text: a backslash
  before a character (`\*`), an entity (`&amp;`), a `<br>` tag. And a unit glued to
  its number, `10km/h`, is not found where the source sets it apart, `10 km/h`.

Last, the author had the tool run on real documents: those of the private
knowledge-base project it comes from, which are not in this repository. That run
changed the tool twice. A quotation that runs over a line break is read now
(entry 52), and a pattern such as `*.md` is expanded by the tool where the shell
leaves it as typed (entry 53). It also found what follows. No rule covers it yet,
and the tests hold an example of each, written for this repository (entry 51):

- **A string in quotation marks inside code is read as a quotation.** A value in a
  command, `reason = "returned to the employee for a missing receipt"`, quotes no
  source. Long enough to be judged, it is reported as `fail`, whether the code is a
  span in a sentence or a block of its own. No rule skips code yet: a citation can be
  set as code too, and skipped it would pass unread.
- **A title shortened inside a word.** A long title cut the way a screen cuts it,
  `Refunds for cancelled reservations of the rea...`, fails against a title that goes
  on with `reading room`. The omission mark says the text was cut, but a fragment may
  not end inside a word. Cut between two words, the same title passes.
- **A label glued to its code by a hyphen.** `RF-Refunds are paid to the card` is read
  like `non-refundable`, as one word, so a quotation that begins at `Refunds` fails.
  With spaces around the hyphen it passes.

None of these lists is closed. Each is what one reading or one run found, not a proof
that nothing else passes or fails.

Each entry of the decision log lists the known limits of its own rule, and the log
ends with what is known and not done. One of them is about languages: the rule against
cutting a word covers the alphabets that have capital letters (Latin, Greek, Cyrillic
and others) and the digits of any script. In other writing systems a quotation may
still begin or end inside a word (entry 14).

<details>
<summary>Every probe of the set, with what the tool said</summary>

```
python -m evaluation
```

```text
BY PROBE
  what a quotation was built to test; "-" for none
  probe                                    rows  as the key  the tool said
  -                                         136         134  ok 60, stitched 8, fail 68
  accent changes the word                     2           0  ok 2
  accents left out                            2           2  ok 2
  attributed to another source                2           0  ok 2
  block quote                                 3           0  unseen 3
  bracketed insertion                         4           4  ok 1, bracketed 2, fail 1
  cut at an apostrophe                        1           0  ok 1
  dash or bullet at the edge                  3           3  ok 3
  footnote mark in a Markdown source          2           2  ok 2
  guillemets                                  2           0  unseen 2
  hyphen at the end of a line                 4           4  ok 4
  link in a Markdown source                   4           4  ok 4
  mismatched pair of marks                    1           0  artifact 1
  nested quotation marks                      2           0  artifact 1, unseen 1
  note number next to a word                  4           3  ok 3, fail 1
  number written differently                  4           3  ok 3, fail 1
  numeral or symbol written out               3           3  fail 3
  omission hides a word                       2           0  ok 2
  page header or footer inside a sentence     2           0  fail 2
  quotation wraps across lines                6           6  ok 4, fail 2
  quoted text that is not a citation          4           0  fail 4
  sentences fused by punctuation              2           0  ok 2
  short piece next to an omission mark        2           2  fail 2
  shorter than 30 characters                 14           3  short 14
  single quotation marks                      3           0  unseen 3
  spaced omission marks                       2           1  ok 2
  stray mark on the line                      2           1  ok 1, artifact 1
  strikethrough in a Markdown source          2           2  ok 2
  table row quoted in one line                1           1  ok 1
  whole words cut at the edge                 3           0  ok 3
```

</details>

## How it works

Five steps, and nothing in them depends on chance or on a model.

1. **Find.** Each line of the document is read for pairs of double quotation marks, in
   the order the marks appear. A quotation left open at the end of a line goes on in
   the next lines of its paragraph. What does not pair is counted as an `artifact` and
   not judged (entries 9 and 52).
2. **Split.** An omission mark, three dots with or without brackets, divides a
   quotation into fragments (entry 10).
3. **Normalize.** Each fragment and every source go through the same normalization:
   lower case, no accents, no sentence punctuation, no Markdown marks, long numbers in
   groups of three digits. An HTML source is turned into text first. A quotation in
   which no fragment is left with 30 characters or more is `short`, and goes no
   further (entries 2, 7 and 8; entries 20 to 30 add one rule each, from an example of
   the labelled set).
4. **Search.** Every fragment is searched, a short one next to a long one too
   (entry 36). A fragment has to be in a source exactly as normalized, and it has to
   begin and end between words. A number with its separators and a hyphenated word
   count as one piece (entry 14). All the fragments in one source, in the order quoted:
   `ok`. All of them found, but in different sources or in another order: `stitched`.
   One missing: `fail`. A `stitched` or `fail` quotation that adds words in square
   brackets is read once more without them. It is `bracketed` when the rest is in one
   source, in the order quoted, and that source uses the added words near the passage
   (entries 28, 33 and 38).
5. **Explain.** For a fragment that was not found, every run of three words votes for
   the place in the sources where the fragment would begin. The places with most votes
   are lined up with it word by word, and the most similar one is printed with its
   score: how alike the two texts are, character by character, from 0 to 1, rounded
   down. When no run of three words is in any source, there is no closest passage,
   which is the usual sign of an invented quotation (entry 11).

## Why no AI, and why no threshold

**No AI.** A quotation claims to be literal, and literal is a question a machine can
answer exactly. A model as the judge would accept a paraphrase as a quotation, would
need a model to run, and could change its answer from one version to the next. The
tool needs no third-party package to run, and a test runs the command under different
hash seeds and compares the output byte for byte (entry 6).

**No threshold.** Tools of this kind often have a second tier: a quotation that is not
found is accepted when its closest passage scores high enough. Here the score only
helps a reviewer read a failure. One command shows why:

```
python -m citation_verifier evaluation/cases/warehouse/summary.md --source evaluation/cases/warehouse/sources
```

```text
  FAIL      line 19: "The speed limit is 10 km/h in the aisles and 15 km/h in the loading area."
            not found: the speed limit is 10 km/h in the aisles and 15 km/h in the loading area
            closest:   the speed limit is 10 km/h in the aisles and 5 km/h in the loading area
                       score 0.99 in evaluation/cases/warehouse/sources/safety-manual.txt
...
  FAIL      line 23: "Pedestrians usually have priority over vehicles."
            not found: pedestrians usually have priority over vehicles
            closest:   pedestrians always have priority over vehicles
                       score 0.92 in evaluation/cases/warehouse/sources/safety-manual.txt
...
  FAIL      line 33: "The safety data sheet of every product stored on site is available at the entrance of the chemica..."
            not found: the safety data sheet of every product stored on site is available at the entrance of the chemical store and in the supervisor s office
            closest:   the safety data sheet of every product stored on site is available at the entrance of the chemical store and warehouse safety manual-page 2 of 3 in the supervisor s office
                       score 0.88 in evaluation/cases/warehouse/sources/safety-manual.txt
```

A speed limit changed from 5 to 15 km/h scores 0.99. `always` replaced by `usually`
scores 0.92. The third quotation is faithful: the source breaks the sentence with a
page footer, and it scores 0.88. Any threshold that accepts the third accepts the
first two. A rule says which difference is ignored and why; a threshold only says how
much (entry 31).

## Installing it

The tool installs on Python 3.11 or later, straight from this repository:

```
python -m pip install git+https://github.com/pedro-de-andrade/citation-verifier
```

That adds one command, `citation-verifier`, and no other package: the tool uses the
standard library only. To build the package, `pip` fetches one small build tool,
flit-core, into a temporary folder. What stays installed is the tool alone (entry 40).

`pip` is not the only way. `pipx install` and `uv tool install` take the same address,
keep the tool in an environment of its own and put the command on the PATH themselves.
They are the way to go in two cases: where `pip` refuses to install outside a virtual
environment, as it does on recent Debian and Ubuntu, and where the folder that `pip`
writes commands to is not on the PATH, which is common on Windows. After `pip install`,
`python -m citation_verifier` runs the same program under its other name. With `pipx`
and `uv tool` only the command does: the package sits in an environment of its own,
out of reach of that `python`.

The tool is not on PyPI yet, so `pip install citation-verifier` is not the way to get it
(entry 39).

## Running it

```
citation-verifier DOCUMENT [DOCUMENT ...] --source PATH [PATH ...]
```

From a clone, with nothing installed, `python -m citation_verifier` takes the same
arguments. The examples of this file are written that way, because the files they
check are in the repository.

| Argument | What it does |
|---|---|
| `DOCUMENT` | document to check; a pattern such as `*.md` stands for the files it matches |
| `--source PATH`, `-s PATH` | source file, or folder of source files (.txt, .md, .markdown, .html, .htm) |
| `--strict` | exit with code 1 when a quotation fails (default: report and exit with code 0) |
| `--min-length N` | a quotation is judged only when one of its fragments has N characters or more after normalization (default: 30); lowering it is not the way to fix a false alarm |
| `--summary` | print one line per document |
| `--json` | print the full result as JSON |

Files are read as UTF-8. A document is never used as its own source, even when it sits
in a folder given as a source. Every other supported file of that folder is one, and
that includes another document checked in the same run: keep the sources in a folder
of their own ([Limits](#limits)).

A pattern stands for the paths it matches, sorted, and each one is read as if it had
been typed: `*` and `?` inside a name, `[...]` for one character of a set, `**` for any
number of folders. Most shells expand a pattern before the tool starts. PowerShell and
the command prompt of Windows hand it over as it was typed, so the tool expands it,
and one command line reads the same files on every system. Among the sources a pattern
may match folders too. An argument that names a file or a folder is never read as a
pattern (entry 53).

The report is written as UTF-8, also when it goes to a file or to another program.
Windows PowerShell 5.1 gets in the way of that: with `>` it reads the report in the
encoding of the console before it writes the file, and accented letters can arrive
damaged. Two ways around it: run the whole command through `cmd /c "... > report.txt"`,
which keeps the file as the tool wrote it, or set the console to UTF-8 first with
`[Console]::OutputEncoding = [Text.Encoding]::UTF8`, after which the letters are right
and the file is in the encoding that PowerShell gives it (entry 53).

### Reading the report

The first line of each document counts its quoted passages by status. The lines under
it list what a reviewer has to look at: `ok` and `short` are only counted.

| Status | Meaning |
|---|---|
| `ok` | every fragment is in one source, in the order quoted |
| `bracketed` | ok only without the words it adds in square brackets, which the source uses near the passage; listed for a reviewer |
| `stitched` | every fragment is in the sources, but in different sources or in another order; listed for a reviewer |
| `fail` | a fragment is in no source, or only by cutting a word or a number; listed with the closest passage |
| `short` | none of its fragments reaches the minimum length; counted, not judged |
| `artifact` | quotation marks that did not pair; listed, not judged |

A quotation may run over a line break, inside one paragraph and over 15 lines at
most. It is checked in fragments: it is split at its omission marks (...). Only `fail`
makes `--strict` exit with code 1.

The quickstart shows two `fail` lines. A document of the labelled set shows the other
three kinds of line:

```
python -m citation_verifier evaluation/cases/release/memo.md --source evaluation/cases/release/sources
```

```text
evaluation/cases/release/memo.md: 22 quoted passages (ok 8, bracketed 1, stitched 1, fail 8, short 2, artifact 2)
  BRACKETED line 7: "The [overtime] alert does not block the schedule."
            found without [overtime], which evaluation/cases/release/sources/release-notes.md uses near the passage
...
  ARTIFACT  line 17: text between two quotations: laptop the new layout is easy to miss:
  ARTIFACT  line 17: unpaired quotation mark: "
...
  STITCHED  line 37: "Passwords must now have at least 12 characters ... Settings marked as locked can be changed only..."
            fragments found in different sources: evaluation/cases/release/sources/release-notes.md, evaluation/cases/release/sources/admin-guide.html
```

The command exits with one of three codes:

| Exit code | Meaning |
|---|---|
| `0` | the report was printed |
| `1` | only with `--strict`: at least one quotation is `fail` |
| `2` | the command could not run: bad arguments, or a file that cannot be read |

`--json` prints every quotation, the `ok` and the `short` ones too. For a quotation
that passes it adds what the text report does not print: the source it was found in
(`found_in`) and how many fragments were looked for (`fragments_checked`).

## Where it comes from

The tool is a public rewrite of a checker first built inside a private knowledge-base
project. There, a reviewer who reopened the sources of documents written by AI found
quotations that the sources did not have. Nothing of that project is here: the code
was written again, and every document, source and count in this repository was made
for it.

The code, the tests, the sample texts, this page and the decision log were written
with an AI coding assistant (Claude Fable 5.2), in working sessions directed by the
author, who answers for what is in them. The author set the scope and the rules of
the work, chose among the alternatives that came with a recommendation and sent some
of them back, and asked for each commit, each review and the run on real documents
(entry 50).

The tool itself runs without any model. The labelled set was written like the rest of
the repository, and [Measured](#measured) says what that means for its counts
(entries 45 and 50).

## The repository

| Path | What it holds |
|---|---|
| `citation_verifier/` | The tool. |
| `examples/` | Two small examples: one in English, and one in Portuguese with an HTML source. |
| `evaluation/` | The labelled set, the command that measures the tool on it and the pinned report. |
| `tests/` | The tests: `python -m pytest`. pytest is the only third-party package they need. |
| `pyproject.toml` | What `pip` reads to install the tool: its name, its command and the versions of Python it installs on. |
| `.github/workflows/tests.yml` | The workflow that runs the tests on GitHub Actions. |
| `DECISIONS.md` | The decision log. |

One of the tests reads this file. It runs each command shown here and compares what
the command prints with the block under it, so a count cannot change without this
README changing in the same commit (entry 34).

A workflow ([.github/workflows/tests.yml](.github/workflows/tests.yml)) runs
`python -m pytest` on every push and every pull request, on Python 3.11, 3.12, 3.13,
3.14 and 3.15, each on Linux, Windows and macOS. Every job installs the package first,
so the tests also start the installed command and compare what it prints with what the
code of the repository prints. This paragraph is compared too: a test reads the
versions and the systems named here and the ones the workflow runs, and fails when
they differ (entries 41 to 43).

## License

MIT. See [LICENSE](LICENSE).
