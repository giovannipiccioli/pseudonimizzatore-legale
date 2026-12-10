# pseudonimizzatore_legale

[Italiano](README.it.md) · **English**

`pseudonimizzatore_legale` is a local Python library for pseudonymizing Italian legal
documents. It replaces detected people and structured personal data with readable,
document-local tags. You can choose which roles to keep visible.

The distribution is named `pseudonimizzatore-legale`; Python imports use the
underscore form `pseudonimizzatore_legale`.

```python
from pseudonimizzatore_legale import anonymize

source = (
    "Il ricorrente Mario Rossi, C.F. RSSMRA80A01H501U, "
    "è rappresentato dall'avv. Laura Bianchi."
)

output, report = anonymize(source)
print(output)
```

```text
Il ricorrente Nominativo_1, C.F. CF_1, è rappresentato dall'avv. Nominativo_2.
```

The returned `report` records what happened. Its `state` lists every person and datum
found, with the decision taken and the tag assigned:

```python
print(report.state["people"])
# [{'name': 'Mario Rossi', 'role': 'ricorrente', 'action': 'redact', 'id': 'p1',
#   'placeholder': 'Nominativo_1'},
#  {'name': 'Laura Bianchi', 'role': 'avvocato', 'action': 'redact', 'id': 'p2',
#   'placeholder': 'Nominativo_2'}]

print(report.state["data"])
# [{'value': 'RSSMRA80A01H501U', 'type': 'cf', 'action': 'redact', 'id': 'd1',
#   'placeholder': 'CF_1'}]

print(report.status)
# passed_checks
```

The state is the record to keep. Edit it to correct the result, pass it back with a new
version of the text, or use it to [restore the originals](#restore-the-originals) in a
text written with the tags.

> [!IMPORTANT]
> This is pseudonymization, not a guarantee of anonymity. `passed_checks` only means
> that the control heuristics found nothing. Review sensitive output before
> publication or disclosure.

## Install

Python 3.10 or newer is required. From a checkout of this repository:

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e ".[dev]"
```

The base engine works offline and has one runtime dependency. Optional transformer NER
also installs PyTorch and related tokenizer packages:

```bash
python -m pip install -e ".[ner]"
```

## What it removes

The default policy redacts detected people across legal document types.

| Evidence | Default action |
|---|---|
| parties, counsel, and private natural persons | replace |
| tax IDs, email/PEC, IBAN and account numbers, phone, payment-card numbers, plates, identity documents and passports, professional register numbers, birth dates | replace |
| residential, elective-domicile, studio and property addresses after their cue, and the address lines of letterheads, signatures and addressee blocks, including a following recognized city | replace |
| birthplace and residence towns (`nato a Stia`), checked against ISTAT's comuni | replace |
| judges and public prosecutors | replace. For published judgments, set `keep_roles=("giudice",)` |
| public bodies, institutions, their office mailboxes and address blocks, and other place names | keep |
| procedural case numbers, ECLI identifiers and the names European cases are cited by (`Scoppola c. Italia`, `C-348/16, Sacko`) | keep |
| private companies | keep; replace likely person-named firms with `companies="person_named"`, or all detected firms with `companies=True` |
| conflicting judicial and private-role evidence for one identity | replace and flag for review |

Every person is tagged `Nominativo_N`. Pass `roles=True` to name the detected role
instead (`Ricorrente_1`, `Resistente_1`, `Difensore_1`); what is removed is the same.

Tags are stable only inside one document. This avoids creating a persistent identifier
that could link the same person across different decisions.

## Configure a run

Pass either a `Config` object or keyword overrides:

```python
from pseudonimizzatore_legale import Config, anonymize

config = Config(
    companies="person_named",
    roles=False,
    first_names=True,
    initials=False,
    keep_roles=("giudice",),  # Preserve identified judges in a published decision.
    keep_case_numbers=True,
    sanitize=True,
    verify=True,
)
output, report = anonymize(source, config)

# Equivalent for one option:
output, report = anonymize(source, companies="person_named")
```

`first_names=True` enables the bundled list of names registered in Italy. It is a weak
signal rather than a replacement dictionary: it seeds an adjacent full name such as
`Ferruccio Malaspina`, never one inside a street, saint's or town name. A listed first
name is removed on its own only as the first name of a person already detected, or
after a salutation or kinship cue (`Caro Paolo,`, `il figlio minore Tommaso`). Set it to
`False` to use only contextual detectors. This also helps on short, non-legal strings,
but it is not a separate general-text policy. The resource is loaded lazily and cached.

`initials=True` replaces the initials that some sources write in place of a name
(`A.G. e S.I. hanno impugnato, nei confronti di S.T.`). Initials are pseudonymous, not
anonymous, so they get tags like any other party. The same letters are also how Italian
law writes its sigle (`P.Q.M.`, `D.P.R.`, `S.U.`), so the shape proves nothing: initials
are taken behind the cues that seed a name (`proposto da`, `nei confronti di`, `avv.`,
`nato a`…) and then wherever else the same letters recur. Sigle (`resources/sigle.json`),
references (`art. 2697 C.C.`, `D.L. n. 78`), a judge's initials and organisations
(`R.B. s.p.a.`) stay. `initials="all"` is for a source known to write its parties as
initials: any initials that nothing excludes are then a person, cue or not. It is off by
default because it changes the output, and it does not belong on text that merely
contains sigle (tax judgments, circulars). Left alone on purpose: initials followed by a
surname in clear (`G.M. Nonno`), four-letter initials, and persons whose initials are
those of a common sigla (`D.M.`).

`companies="person_named"` is deliberately precision-first. It replaces companies
with explicit family wording (`F.lli`, `Fratelli`, or `Eredi`) and simple names made
of two surname-shaped words joined by `e` or `&`, such as `Mazzetti e Franchi s.r.l.`.
It leaves ambiguous brand-like names such as `Labium spa` and `Etofi srl`, along with
many genuine single-surname firms. This is a small spelling heuristic, not a surname
registry or a claim of complete coverage. Use `companies=True` when broader company
removal is more important than precision.

There is one document-agnostic `legal` pipeline. Legacy `cassazione` and `generic`
profiles are aliases, not court-specific routers. `profile="query"` only skips the
long party-block scan for short interactive strings.

## Identity consistency

Once a person is found from strong legal context, the library propagates likely local
aliases. A surname-first header, ordinary prose, and a bare distinctive surname can
therefore receive the same tag:

```python
decision = """sul ricorso proposto da
BENATTI ROSSELLA
-ricorrente-
Rossella Benatti insiste. La Benatti ricorre.
"""

output, report = anonymize(decision)
print(output)
print(report.state["people"])
# [{'name': 'BENATTI ROSSELLA', 'role': 'ricorrente', 'action': 'redact', 'id': 'p1',
#   'placeholder': 'Nominativo_1', 'aliases': ['Rossella Benatti']}]
```

Judicial protection is span-local. A judge named `ROSSI MARIO` cannot globally shield
a different party named `ROSSI LUCIA`.

## Understand the report

The most useful fields are:

- `status`: `passed_checks`, `needs_review`, or `not_run`;
- `state`: the record of the run, one row per person or datum with its decision and
  tag, plus the decisions about single passages. Save it to review, replay or restore;
- `residuals`: possible personal data still present in the returned output;
- `warnings`: conflicting evidence that requires review;
- `decisions`: every accepted keep/redact decision, with its offsets and evidence;
- `replacement_spans`: normalized-input offsets of actual replacements;
- `mapping`: a summary for reading, one original value per tag replaced in this text.
  A value given two tags is left out; keep `state`, not this;
- `risk`: compatibility triage score; prefer `status` and concrete findings.

`state`, `mapping` and batch `*.map.json` files contain the original sensitive values.
Treat them as sensitive data. Sidecars are excluded by `.gitignore`.

## Add optional NER

NER is another person detector inside the same pipeline, not a separate anonymizer:

```python
output, report = anonymize(
    source,
    ner="DeepMount00/Italian_NER_XXL_v2",
    ner_threshold=0.3,
    ner_device="cpu",
)
```

For a recall-first union of two models:

```python
output, report = anonymize(
    source,
    ner=(
        "DeepMount00/Italian_NER_XXL_v2",
        "Davlan/xlm-roberta-base-ner-hrl",
    ),
    ner_threshold=0.3,
)
```

Model weights are downloaded by Hugging Face on first use unless already cached. The
text itself is processed locally. Review each model's license and data policy before
deploying it.

## Process a directory

```python
from pseudonimizzatore_legale import anonymize_batch

summary = anonymize_batch(
    "decisions-in",
    "decisions-out",
    workers=4,
    sidecar=True,
    resume=True,
)

for item in summary["review_queue"]:
    print(item["dst"], item["status"], item["residuals"])
```

Source and destination trees must be disjoint. Writes are atomic, destination symlinks
are rejected, and invalid UTF-8 becomes a per-file error. Resume is opt-in. With
sidecars, it validates source and output hashes, configuration, report schema, and
engine version before skipping a file.

For NER batches, start with `ner_device="cpu"`: several worker processes competing for
one accelerator can be slower than CPU workers. Use an immutable local model snapshot
for reproducible resumed runs.

## Playground

[`notebooks/01_playground.ipynb`](notebooks/01_playground.ipynb) is an executable,
annotated tour covering the one-line API, configuration, alias consistency, review
status, optional NER, and file processing. Install the notebook dependencies first:

```bash
python -m pip install -e ".[notebooks]"
jupyter lab notebooks/01_playground.ipynb
```

Every identity in the notebook and committed evaluation corpus is invented.

## Measured performance

These benchmarks use `keep_roles=("giudice",)`. The repository includes 124 annotated fixtures spanning tax, civil, administrative
(Consiglio di Stato and TAR), accounting, Cassazione, and EU material. Complete-entity
recall is all-or-nothing: one surviving alias fails that identity.

| Configuration | Complete entities | Surface recall | Span precision lower bound | Protected kept | Complete documents |
|---|---:|---:|---:|---:|---:|
| contextual baseline (`first_names=False`) | 448/488 (91.8%) | 705/768 (91.8%) | 782/942 (83.0%) | 722/726 | 97/124 |
| judgment policy (+ first-name list) | 472/488 (96.7%) | 746/768 (97.1%) | 817/989 (82.6%) | 718/726 | 111/124 |
| + Italian NER XXL, list disabled | 475/488 (97.3%) | 748/768 (97.4%) | 836/1126 (74.2%) | 698/726 | 111/124 |
| default + Italian NER XXL | 477/488 (97.7%) | 751/768 (97.8%) | 838/1130 (74.2%) | 696/726 | 113/124 |

All four configurations remove 115/115 annotated structured identifiers. The name
list raises complete-name recall from 89.3% to 95.7% with no model dependency. The
review heuristic catches every document with an annotated residual, but remains a
deliberately noisy review queue rather than a safety certificate.

See [`evaluation/RECALL_BENCHMARK.md`](evaluation/RECALL_BENCHMARK.md) for definitions,
source-level results, trade-offs, and reproduction commands.

## When you already know a name

If your case metadata names a party or a judge, you can supply those names on the
first pass. Here the decision mentions the claimant only by surname.

```python
from pseudonimizzatore_legale import anonymize

case = {"people": [{"name": "Marta Zappacosta", "role": "ricorrente"}]}
text, report = anonymize("Zappacosta firma.", roles=True, state=case)
assert text == "Ricorrente_1 firma."
```

Use `report.state` as the starting point for review. Pass the edited state back
as `state=` to replay custom placeholders and individual choices after
changing the source text. The [API guide](API_SPEC.md) walks through a meeting note and a legal document.

## Restore the originals

A text written with the tags, such as a language model's answer about the
pseudonymized document, gets its originals back from the same state:

```python
from pseudonimizzatore_legale import anonymize, restore

output, report = anonymize("Il ricorrente Mario Rossi, C.F. RSSMRA80A01H501U, ricorre.")
text, restoration = restore("Nominativo_1 (CF_1) può impugnare l'avviso.", report.state)
assert text == "Mario Rossi (RSSMRA80A01H501U) può impugnare l'avviso."
```

`restoration.unknown` lists tag-shaped words the state does not know, such as an
invented `Nominativo_9`; they stay in the text. The state is the key: whoever holds it
can restore every tag. See the [API guide](API_SPEC.md#restoring-the-originals).

## Tests

The deterministic test suite and anonymized evaluation fixtures are included:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python evaluation/build_corpus/check_fixtures.py
python evaluation/score_corpus.py
```

Optional real-model tests run automatically when the Italian XXL model is already in
the Hugging Face cache. There is no CI: [`CONTRIBUTING.md`](CONTRIBUTING.md) lists what to
run before a change, the playground included.

## Design and project layout

The short version of the pipeline is: normalize, collect evidence, resolve local
identities, apply late span-level policy, render once, and scan the output for review.
See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the reasoning and extension points.

```text
pseudonimizzatore_legale/ runtime package
tests/                   unit and integration tests
notebooks/               executable user playground
evaluation/corpus/       124 fixtures with invented identities
evaluation/              scorers and corpus-building utilities
```

## Origin and acknowledgement

This project started from [**Anonimator**](https://github.com/avvocati-e-mac/anonimator),
the offline legal-document pseudonymizer created by **Filippo Strozzi**. In particular,
Anonimator provided the starting ideas and patterns for Italian legal roles, structured
identifiers, local processing, and hybrid regex/NER detection.

This repository reworks that starting point as a document-agnostic, test-driven Python
library with late policy resolution, document-local identity propagation, residual
review, batch safety, and entity-level evaluation. Thank you to Filippo Strozzi for
making the original project available.

## Contributing, security, and license

See [`CONTRIBUTING.md`](CONTRIBUTING.md) before sending a change. Never submit real
personal data in an issue, test, or fixture. Security and privacy reports should follow
[`SECURITY.md`](SECURITY.md).

MIT licensed. See [`LICENSE`](LICENSE). The license preserves the copyright notice for
the Anonimator-derived portions as well as this Python implementation.
The bundled first-name resource has separate attribution under CC BY 4.0; see
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
