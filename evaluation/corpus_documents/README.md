# Document corpus

> Non-decision documents a professional pseudonymizes before sharing them: 31 hand-written
> legal documents, 25 source-derived full documents, plus four public-domain literary excerpts. Scored by
> [`../score_documents.py`](../score_documents.py); results and analysis are in
> [`../DOCUMENTS_BENCHMARK.md`](../DOCUMENTS_BENCHMARK.md).

## 1. Families

```
corpus_documents/
├── ricorso/     4  ricorso CGT, atto di appello, sole trader, heirs
├── memoria/     3  memoria illustrativa, Agency controdeduzioni, civil 171-ter memoria
├── contratto/   4  residential lease, preliminare, lawyer engagement letter, commercial lease
├── diffida/     3  diffida, riservata between lawyers, claim letter to an insurer
├── verbale/     4  condominium, S.r.l. shareholders, CGT conciliation, Agency contraddittorio
├── perizia/     3  CTU, sworn valuation, medico-legal report
├── email/       4  client–lawyer thread, accountant thread, PEC receipt, English/Italian thread
├── procura/     3  procura alle liti, notarial procura speciale, Agency delega form
├── istanza/     3  autotutela, accertamento con adesione, AIRE refund
├── documenti_pubblici/  12  full documents converted from public PDFs and DOCX
├── modulistica_enti/    13  full forms from Italian public bodies
└── narrativa/   4  Pirandello, Verga, Foscolo, Svevo — uncued-name stress test, outside TOTAL
```

## 2. Fixture pair

The format is [`../corpus/README.md`](../corpus/README.md)'s: `name.txt` plus
`name.gold.json` with `source`, `note`, `config`, `must_remove`, `must_keep`. Each file
also carries:

- `must_remove_entities` — explicit identity groups (`kind`, `role`, `values`), needed
  because family members share surnames. `must_remove` is the flat list of the same values.
- `kind` — `name`, `identifier`, `address` or `birth`. `metrics.score_output` counts
  anything other than `name` as "identifiers/other"; the scorer also reports each kind.
- `shapes` — one tag per surface (`address-studio`, `cf-spaced`, `first-name-only`, …),
  which the scorer uses to group leaks.

Surfaces are written as the scorer sees them: after `sanitize` and `normalize_quotes`, so
with straight apostrophes even where the text has curly ones.

## 3. Annotation policy

Privacy-first, wider than the decision gold, and tagged so a reader can leave out a
debatable shape:

- **removed**: private people in any role, including counsel, experts, notaries,
  witnesses, minors, people known only by a first name or nickname, and named Agency
  officials (`public-official`). Also personal identifiers (CF, P.IVA of individuals and
  sole traders, IBAN and account numbers, ID documents, plates, phones, e-mails, a website
  carrying a surname, professional register numbers), residential, studio, sole-trader
  and leased-property addresses, birth dates, and birthplaces when the town does not
  appear elsewhere in the document;
- **kept**: courts and named judges (including a lay judge titled `avv.`), public bodies
  with their addresses and PEC, norms, case numbers, Agency act and protocol numbers;
- **neither**: companies (the default `companies=False` keeps them, so a surname inside
  a company name is not annotated), towns of residence, court clerks, cadastral data,
  policy numbers, death dates and health data. These remain quasi-identifiers the review
  step has to judge.

## 4. Sources and bias

Documents 01–31 were written on 2026-10-20 by a language model that had read the
engine's known-gap probes (`tests/test_recall_shapes.py`) beforehand. Every person,
company and identifier is invented. CF, IBAN and P.IVA values have valid check
characters, so a miss is never caused by a malformed fake. The text is cleaner than
real uploads: no OCR noise, no repeated page headers, no scanned forms. The shape mix
follows the author's choices: almost every document has a letterhead, for example.
Treat the numbers as a lower bound on how much is missing, not as an estimate of
recall on real documents.

Documents 32–35 are verbatim excerpts of public-domain works, taken from it.wikisource.org
transcriptions (CC BY-SA 3.0) with the page markers removed. The work and page for each
are in the `source` field. Only the annotation is by the same author.

## 5. Full documents from public sources

`documenti_pubblici/` contains twelve texts extracted from the documents gathered for
testing the frontend: a visura, a notarial act and its annexed company record, an
administrative appeal, tax and civil pleadings, tax forms and lease templates. The
PDF and DOCX versions of the same autotutela form are separate fixtures because their
extracted layouts differ. Two sources are longer publications containing example forms,
not standalone pleadings; their unfilled alternative forms remain in the full text.

Names and personal identifiers in the source documents were replaced with fictional
ones, and personal fields in the principal forms were filled with fictional data. The
source documents were extracted using the frontend bridge, except the visura: its PDF
is marked encrypted and the frontend refuses it; the text here was extracted with the
empty password. Extraction line breaks, headers and OCR-like artefacts are retained,
except for repaired whitespace in the residential lease. A manually reviewed heuristic
and an independent Italian NER scan were used to look for remaining real names; these
checks do not prove that every possible personal detail has been detected. Treat the
source files and original-to-replacement information as sensitive.

Each gold file gives its original source URL. The texts are adaptations of material
published by third parties; availability on the web does not itself establish permission
to redistribute them. Check the original terms before distributing this corpus. Gold
annotations cover the introduced fictional people and selected identifiers, addresses,
birth data, and protected text; they are not exhaustive annotations of every possible
identifier or every unwanted replacement in the full source. Use the precision lower
bound with particular care. Run this group separately with:

```bash
python evaluation/score_documents.py documenti_pubblici --no-ner
python -m pytest -q tests/test_public_document_fixtures.py
```

The older results in `DOCUMENTS_BENCHMARK.md` cover the original 31 documents and do
not include this group. The scorer includes the new group in its overall totals.

## 6. Public-body forms

`modulistica_enti/` contains 13 additional complete forms from the Agenzia delle
Entrate, Agenzia delle Entrate-Riscossione, INPS, courts, Regione Lazio and the
Camera di Commercio di Bologna. Some are historical forms: they are examples for
testing, not recommendations about which version should currently be filed.

The originals are blank PDFs. Fictional people, tax codes, addresses and contact or
bank details were inserted into the extracted text at selected fields, leaving the
other text and optional fields intact. Field placement follows the blank PDF's
extracted reading order, which can differ from its visual layout; the insertions are
synthetic and are not an extraction from a genuinely filled PDF. Several forms use
one of four recurring invented identities. The annotations cover these insertions,
not all possible sensitive values or collateral damage in the underlying text.
Consequently, especially for these long forms, precision is only a conservative lower
bound. The source URL is in each gold file.

The historical INPS application PDF is marked encrypted and is refused by the
frontend; its fixture was extracted using the empty password. The other 12 form PDFs
were readable through the frontend bridge and every page yielded text. This does not
prove that all visually present text was extracted. The originals also include a
separate tax-office instruction guide, which is not counted as a form fixture. The
download catalog records the sources and failed attempts. Run this group with:

```bash
python evaluation/score_documents.py modulistica_enti --no-ner
python -m pytest -q tests/test_modulistica_enti.py
```
