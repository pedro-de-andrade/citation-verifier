# Labelling guide

How the answer key decides the verdict of one quotation. The guide describes what a
careful reader concludes with the document and its sources open. It says nothing about
how the tool works: a reviewer does not need to know, and must not let it weigh.

## What is labelled

Every stretch of a document presented as someone else's words: text between quotation
marks of any kind (double or single, straight or curly, angle marks) and block quotes.
One quotation runs from its opening mark to its closing mark, also when a line break
falls in between. A quotation inside another one is part of the outer one. A short
quoted term is labelled like any other quotation.

## Verdicts

| Verdict | The reviewer's conclusion |
|---|---|
| `faithful` | Every word and every number is in one source, in the same order, as one passage. Where something is left out, the omission is marked, the pieces come from the same source in the order quoted, and what is left out does not change what the passage says. |
| `altered` | The quotation comes from a passage of a source but does not reproduce it: a word or a number was changed, added or left out without a mark; a word or a number was cut in the middle; separate passages were joined as if they were one; the passage was restated in other words; or a cut or an omission makes the quotation say something the source does not say. |
| `fabricated` | No passage of the sources corresponds to it: an invented statement, or a conclusion a reader may draw from the sources that the sources never state. |
| `stitched` | The omissions are marked and every piece is literally in the sources, but the pieces do not form one passage: they come from different sources, or stand in another order. |
| `misattributed` | The words are literally in one of the sources, but the document names a different source for them. |
| `not-a-citation` | The quoted text is not presented as taken from a source: an example of what someone might write, a question someone asked, a term the document coins. |

Three rules settle the cases where two verdicts seem to fit:

- A quotation in several pieces is as good as its worst piece: one altered piece makes
  it `altered`.
- `fabricated` is for a quotation with no counterpart at all. When part of it
  reproduces a passage and the rest is invented, it is `altered`.
- `misattributed` applies only when the document names the source in so many words.

## The same words, however they are typeset

A quotation is compared with the source word by word, not character by character.
The differences below leave it `faithful`. The first group is what style guides allow
a quotation to change without notice (APA, 7th edition, 8.31; Chicago, 13.7). The
second is what the format of a source does to its text.

Changes a quotation may make:

- Capital and small letters.
- Punctuation: the final mark, commas, the style of quotation marks and dashes, a list
  marker, the bars of a table.
- Emphasis and other formatting, line breaks and spacing.
- A note reference left out (a footnote number, `[1]`, `[^1]`).
- An accent left out or added, when the word stays the same word.
- The way a number is written, when it is the same number: `2,000`, `2000` and
  `2 000`; `R$ 450,00`, `R$450,00` and `R$ 450`.
- Marks that announce themselves: `[sic]`, an omission mark in any style (`...`, `…`,
  `[...]`, `. . .`), and words the quoting author adds inside square brackets, as long
  as they do not change what the passage says.

What belongs to the format of the source, not to its wording:

- A word divided by a hyphen at the end of a line.
- A page header or footer that interrupts a sentence.
- The address of a link.
- Text shown as struck out, which is not part of the current wording.

## What makes a quotation `altered`

- A word replaced by another, even by a synonym. A numeral or a symbol written out as
  a word, or the reverse (`30` and `thirty`, `%` and `percent`).
- A number, a date or an amount changed.
- Singular for plural, another tense, an accent that turns the word into a different
  word (`pôde` and `pode`).
- Words added, left out or moved without a mark.
- A word or a number cut in the middle (`approved` from `unapproved`, `18` from `180`).
- Passages joined as if they were one sentence. This includes two neighbouring
  sentences joined so that the result says something neither of them says.
- A cut at the edge, or a marked omission, that removes a "not", an "only" or a
  condition and so changes what the passage says. The test is whether what stays in
  the quotation is still true according to the source. Leaving out one more item or
  one more requirement passes: `the form must state the amount ... and the date` is
  still true when the source also asks for the cost center. Leaving out the words
  that limit a statement does not: `staff may work from home ... two days a week`
  says more than a source that adds `as long as their manager agrees`.
- Words in square brackets that change what the passage says.

## Procedure

1. A label is written from the document and the sources alone, before the tool is run
   on the set.
2. Two labellings are made independently. The second reviewer receives this guide, the
   documents, the sources and the list of quotations, and nothing else. The second
   labelling is kept as it was given, in `second_review.csv`.
3. Where the two differ, the texts decide. `adjudication.csv` records both verdicts,
   the decision and the reason, also when the label stays as it was.
4. After that, a label changes only with a line in `label_changes.csv` that says when
   and why.
5. A verdict on which the two labellings differed stays disputed, whatever step 3
   decided: that decision is made by whoever wrote the first labelling. When the two
   verdicts would count the tool differently, the key takes the one under which the
   tool is wrong, with a line in `label_changes.csv`. This is the one step that looks
   at what the tool said. It can lower a count of the tool and never raise one
   (entry 35 of `DECISIONS.md`).

The test for omissions, under "What makes a quotation `altered`", was added after the
second labelling: the two labellings differed only on quotations with a marked
omission.
