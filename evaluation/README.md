# Evaluation

A labelled set that measures the tool: sample documents that quote their sources, an
answer key that says what a reviewer concludes about each quotation, and a command
that runs the tool on the set and compares the two.

```
python -m evaluation               # the report
python -m evaluation --details     # the report, plus one line per quotation
python -m evaluation --save        # also rewrite report.txt
python -m evaluation --set FOLDER  # the report of another set, laid out like this one
```

Run it from the root of the repository. The same set always gives the same report.
`report.txt` is the pinned copy, and a test fails when the command prints anything
else.

The [README](../README.md#measured) of the repository shows the rates of that report
and how to read them. This page explains the files behind them.

Everything under `cases/` is sample text written for this repository. Some of the
quotations are wrong on purpose. The documents, the sources and the answer key were
written by a language model, Claude Fable 5.2, in a working session directed by the
author of the repository, and the second labelling was made by another model, Claude
Opus 5.5. The author has not labelled the set, and no other person has.

## Files

| File | What it holds |
|---|---|
| `cases/<case>/*.md` | The documents: two per case, one `tuning` and one `held-out`. |
| `cases/<case>/sources/` | The sources that the documents of the case quote. |
| `LABELING.md` | How a verdict is decided. |
| `answer_key.csv` | One row per quotation, with its verdict. |
| `second_review.csv` | A second labelling, kept as it was given. It was made by a language model that received only the guide, the documents, the sources and the list of quotations. |
| `adjudication.csv` | Where the two labellings differed: both verdicts, the decision and the reason. |
| `label_changes.csv` | Labels changed after adjudication, each with its reason. |
| `report.txt` | What the command prints for this set. |
| `measure.py` | The command. |

## Columns of the answer key

| Column | Meaning |
|---|---|
| `id` | `<case>-<document>-<number>`, in the order of the document. |
| `part` | `tuning` or `held-out`. A rule is written against the tuning documents and then counted on both. |
| `document`, `line` | Where the quotation opens, under `cases/`. |
| `quotation` | The text between the marks. A line break is written as a space. |
| `verdict` | What a reviewer concludes: `faithful`, `altered`, `fabricated`, `stitched`, `misattributed` or `not-a-citation`. `LABELING.md` defines each. |
| `kind` | How the quotation was made: `copied`, `number changed`, `invented` and so on. |
| `probe` | The difficulty it was built to test, if any: `link in a Markdown source`, `quotation wraps across lines` and so on. |
| `source` | The source that holds the passage, when there is one. |
| `note` | What the source says, or why the row is there. |

## What the tool said

The report gives every quotation of the key one of seven outcomes. The first six are
the statuses of the tool, in the words of its help text
(`python -m citation_verifier --help`). The seventh exists only here.

| Outcome | Meaning |
|---|---|
| `ok` | every fragment is in one source, in the order quoted |
| `bracketed` | ok only without the words it adds in square brackets, which the source uses near the passage; listed for a reviewer |
| `stitched` | every fragment is in the sources, but in different sources or in another order; listed for a reviewer |
| `fail` | a fragment is in no source, or only by cutting a word or a number; listed with the closest passage |
| `short` | none of its fragments reaches the minimum length; counted, not judged |
| `artifact` | quotation marks that did not pair; listed, not judged |
| `unseen` | not read as one quotation; nothing reported |

A fragment is a quotation, or each part of one that is split at its omission marks.

A quotation of the key that the tool read from its opening mark to its closing mark
takes the status the tool gave it. One that the tool did not read that way is `fail`
when the tool failed a piece of it, `artifact` when the tool reported an artifact on
one of its lines, and `unseen` otherwise.

The tool judged a quotation "as the key" when it said `ok` or `bracketed` for a
faithful one, `fail` for an altered or fabricated one, `stitched` for a stitched one,
and anything but `fail` or `stitched` for text that is not a citation. A misattributed
quotation never counts: the tool cannot know which source a document names.

[DECISIONS.md](../DECISIONS.md), entries 16 to 19, records why the set is built this
way and what it cannot show. Entry 33 records why `bracketed` is counted apart,
entry 35 how a verdict that the two labellings dispute is counted, entry 37 what the
second labelling said the set does not cover, and entry 45 who wrote the set and who
labelled it.
