# Evaluation

A labelled set that measures the tool: sample documents that quote their sources, an
answer key that says what a reviewer concludes about each quotation, and a command
that runs the tool on the set and compares the two.

```
python -m evaluation            # the report
python -m evaluation --details  # the report, plus one line per quotation
python -m evaluation --save     # also rewrite report.txt
```

Run it from the root of the repository. The same set always gives the same report.
`report.txt` is the pinned copy, and a test fails when the command prints anything
else.

Everything under `cases/` is sample text written for this repository. Some of the
quotations are wrong on purpose.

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

The report gives every quotation of the key one of seven outcomes.

| Outcome | Meaning |
|---|---|
| `ok`, `bracketed`, `stitched`, `fail` | The tool read the quotation from mark to mark and judged it. `bracketed` is a quotation that passes once the words it adds in square brackets are set aside. The tool lists it for a reviewer. |
| `short` | Read, and set aside as too short to check. |
| `artifact` | Not read as one quotation. The tool reported an artifact on its line. |
| `unseen` | Not read as one quotation, and nothing reported. |

The tool judged a quotation "as the key" when it said `ok` or `bracketed` for a
faithful one, `fail` for an altered or fabricated one, `stitched` for a stitched one,
and anything but `fail` or `stitched` for text that is not a citation. A misattributed
quotation never counts: the tool cannot know which source a document names.

`DECISIONS.md`, entries 16 to 19, records why the set is built this way and what it
cannot show. Entry 33 records why `bracketed` is counted apart.
