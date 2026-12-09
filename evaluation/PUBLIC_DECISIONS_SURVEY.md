# Public decisions: exploratory sample

The source is the user's `~/Documents/trib_data_unzipped` collection. The
[manifest](public_decisions_sample.json) identifies 96 public decisions by path relative
to that directory and SHA-256 of the source file. It contains paths and aggregate run
results, not document text or gold labels. These are **not yet a reviewed benchmark**.

## Sample and method

We selected eight `.txt` files per source/year directory by the lowest SHA-256 hash of
filename, then ran the default deterministic engine with `keep_roles=("giudice",)`.
The strata are BDGT tax decisions for 2021–2026, consolidated Cassazione decisions for
2010, 2020 and 2024, and Constitutional Court decisions for those same three years.
All 96 selected files decoded as UTF-8 and were under 500,000 bytes. No two selected
files had identical content hashes. Selection is reproducible from the directory
contents, but is not a representative sample of all legal documents: the strata were
chosen and equally weighted, and the same decision can appear in multiple source
collections. No NER model was used.

The sampled directories contain 986,151 tax files, 179,841 Cassazione files and 869
Constitutional Court files. These are counts of `.txt` files in **those selected year
directories**, not totals across the wider collection. The top-level administrative
justice `txt_norm` directory was empty of text files when inspected. Other folders,
including ECHR and massime, were found but not included in this first sample.

| Source | Documents | At least one replacement | Flagged for review | Review findings |
|---|---:|---:|---:|---:|
| BDGT | 48 | 39 | 46 | 167 |
| Cassazione | 24 | 0 | 17 | 31 |
| Constitutional Court | 24 | 24 | 24 | 134 |

The numbers are workload indicators, **not accuracy scores**. A replacement is not
necessarily correct; a review finding is not necessarily a leak. Several inputs
already contain pseudonymized tags, especially in the Cassazione sample. The sample
contains no adjudicated labels, so neither recall nor false-positive rate can be
computed from it. The counts describe the initial survey, before the follow-up fixes
covered by the excerpt tests.

## Observations to investigate

- In `bdgt/scraping_bdgt_2021_txt_norm/Sentenza_V22_1624_2021.txt`, the engine
  replaces `1078138140104036` as a payment-card number, although the surrounding text
  describes it as the number of an `avviso di accertamento`. In
  `Sentenza_V10_6282_2021.txt`, two numeric items in tax-debt lists are also tagged as
  card numbers. These are concrete candidates for false-positive regression tests;
  establish the intended policy and confirm the surrounding text before changing rules.
- In `corte_cost/corte_cost_txt_norm/2010/ECLI_IT_COST_2010_375.txt`, names in the
  Constitutional Court's bench list, including `Alfio FINOCCHIARO` and `Franco GALLO`,
  are replaced despite `keep_roles=("giudice",)`. The list is introduced by `Giudici`.
  This is a candidate for a judicial-role detection improvement, with a negative test
  to avoid treating unrelated names as judges.
- Review findings include legal and institutional phrases, such as `La Commissione`,
  and case-citation fragments. These illustrate the review burden but are not an
  exhaustive manual classification of the findings.
- Some Cassazione documents already contain tags such as `Ricorrente_1`; the coverage
  check can report a long document with no new replacements. Whether that warning is
  useful depends on whether the existing tags cover every sensitive value; the presence
  of a tag alone cannot establish completeness.

Follow-up changes address the observed counsel cue, tax-number context, and boundaries
between party details and later sections. The excerpt tests now pass for those cases;
the Constitutional Court bench remains a known gap. These examples do not prove that
the fixes cover every format.

Focused excerpts from these documents are covered by
[`test_public_decision_excerpts.py`](../tests/test_public_decision_excerpts.py); names
are invented where necessary, and known gaps use strict expected failures. They check
specific behaviors, not completeness of the source documents. A broader reviewed set
of originals and outputs is still needed for accuracy and verification measurements;
the manifest alone cannot provide them.
