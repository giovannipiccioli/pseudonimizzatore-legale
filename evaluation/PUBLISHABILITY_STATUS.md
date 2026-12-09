# Publication audit: collected documents

Status as of 9 December 2026. Passing tests do not establish that their inputs
may be published. This is a working inventory, not legal clearance.

| Collection | Count | Status |
| --- | ---: | --- |
| `corpus_documents/modulistica_ccby` | 6 | Source-derived, AIFA/AgID default CC BY 4.0 cited, synthetic test identities. Check source-specific exceptions. |
| `corpus_documents/sintetici_fonti_2026` | 23 | Independently written fictional cases; sources identify the inspiration, not copied full documents. |
| `corpus_documents/atti_professionali_2026` | 35 | Four independently written fictional replacements; the other 31 source-derived texts still require source-by-source reuse and privacy review. |
| `corpus_documents/documenti_pubblici` | 12 | Source-derived texts; reuse conditions and residual personal information have not been established for all fixtures. |
| `corpus_documents/modulistica_enti` | 13 | Source-derived public-body forms; reuse conditions have not been established for every source. |

The four fictional replacements in `atti_professionali_2026` replace earlier
texts with real personal information. They are marked `fixture_mode: synthetic`
in their gold files and are not complete transcriptions of their sources. The
downloaded originals remain in the private documents collection outside this
repository.

The 56 remaining source-derived fixtures in the last three rows above must not
be represented as cleared for publication solely because they appeared online.
Some are from commercial publishers or an organization with an explicit
copyright notice. A complete audit must check each source's applicable terms,
any third-party material, and remaining personal data, then retain a permitted
adaptation or replace it with an explicitly synthetic case.

The scope also includes tests outside these collections. For example,
`tests/test_public_decision_excerpts.py` contains source-derived excerpts and
real-looking procedural identifiers. The decision corpora under `corpus/` and
other tests have not been fully audited in this pass. Do not treat this inventory
as evidence that the whole repository is safe to publish.
