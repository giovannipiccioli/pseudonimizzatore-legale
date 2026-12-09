# Verification audit

The review checks were audited before the follow-up fixes to party blocks and tax
references, with the first-name list enabled and `keep_roles=("giudice",)`, plus any
settings in each gold file. Counts should be remeasured before using them for the current
engine. This
covers 124 decision fixtures, 31 legal-document fixtures, and four narrative stress
fixtures. The first two sets are shown separately because their composition differs;
the narrative texts are not ordinary client documents. No NER model was run.

For each document we ran `analyze` once and `render` with all checks, then rendered the
same analysis six more times, each time omitting one verification check. This is an
ablation: it preserves warnings, protected spans and interactions with the remaining
checks. We compared findings with occurrences of gold `must_remove` values still present
in the output. An overlap indicates that a finding points at some annotated residual;
it need not cover the entire value. Overlapping gold values can count as separate
occurrences. Values are matched as the corpus scorer matches them: exactly, at word
boundaries, in output coordinates.

## Findings in the normal run

| Check | Decisions: findings / overlaps | Legal documents: findings / overlaps | Narrative: findings / overlaps |
|---|---:|---:|---:|
| Structured identifiers | 0 / 0 | 0 / 0 | 0 / 0 |
| Private-role cue | 0 / 0 | 0 / 0 | 0 / 0 |
| Capitalized name shape | 254 / 14 | 81 / 4 | 9 / 4 |
| Name after title | 1 / 0 | 3 / 3 | 0 / 0 |
| Known alias | 13 / 0 | 0 / 0 | 0 / 0 |
| Long document with no replacements | 13 / not applicable | 0 / not applicable | 1 / not applicable |

The numbers count *reported* findings, not all rules that matched: findings sharing
coordinates and kind are deduplicated and a later check can replace the source label of
an earlier finding. The title check also suppresses a finding when a person finding
already overlaps it. A finding without a gold overlap is **not necessarily false**: the
gold annotations are not exhaustive. A document with no gold residual is only clean with
respect to its annotations.

## Effect of omitting checks

- With all checks and warnings, 12 of 13 decisions with an annotated residual and all 9
  legal documents with an annotated residual were marked for review. One decision with
  a bare-surname residual was not flagged. The same check also marked 87 of 111
  annotation-clean decisions and 16 of 22 annotation-clean legal documents for review.
- Removing the name-shape check would leave 9 of those 12 flagged decisions and 6 of
  those 9 flagged legal documents without a review status. It would also remove the
  review status from 64 annotation-clean decisions and 16 annotation-clean legal
  documents. These are document-level counts, and include the effects of other checks
  and warnings.
- Removing the title check would leave three annotated residual occurrences in legal
  documents without an overlapping finding, although all three documents would still
  be flagged by another finding. The name-shape check is unable to flag every surname
  standing alone after a title.
- The coverage check was the only reason for review in six annotation-clean decisions;
  it was also the only review trigger for one narrative fixture with annotated
  residuals. Its document-level finding has no location to overlap with a residual.
- Structured, private-role and alias checks did not provide a unique annotated residual
  or a unique review status on the 155 legal fixtures under this configuration. This is
  not proof that they are useless: saved reviewer choices, unusual overlaps and other
  input formats are not represented by this run.

## Assessment

The name-shape check has a measurable role and a substantial triage cost. The title
check adds useful locations even when another finding already flags the document. The
coverage check is a coarse warning, not a name detector. No deletion is justified by
this small, non-exhaustively annotated corpus alone. In particular, reusing a structured
detector in verification is not an independent check on formats that detector misses;
its possible value is finding a recognized identifier that survived policy and rendering.

The checks were developed with knowledge of parts of these fixtures. Real documents,
OCR, reviewer-supplied state and unannotated sensitive data may behave differently.
Review status is not a guarantee of anonymity, and non-overlap with an annotation is not
a measured false-positive rate. Before changing checks, collect representative reviewed
outputs with adjudicated findings and compare missed leaks as well as review effort.
