# Architecture

The library pseudonymizes one Italian legal document at a time. It collects evidence
against a stable normalized text, decides which spans to keep or replace, and rewrites
that text once. No identity or placeholder is shared between documents unless the
caller supplies saved review state.

```mermaid
flowchart LR
    A[Input] --> B[Normalize]
    B --> C[Collect evidence and resolve people]
    C --> D[Propose spans]
    D --> E[Apply policy and resolve overlaps]
    E --> F[Allocate tags and apply review choices]
    F --> G[Render once]
    G --> H[Verify output for review]
    H --> I[Output and report]
```

## A document through the pipeline

Take this short example, with `keep_roles=("giudice",)`:

```text
Il Presidente dott. Mario Rossi; il ricorrente Luca Balestri, C.F. RSSMRA80A01H501U, ricorre. Balestri insiste.
```

1. **Normalize.** `text.py` normalizes characters and quotes and, by default, removes
   light markup and repairs some extraction artefacts. Here the text stays the same.
   Every input span below refers to this normalized text, which can differ from the
   original. `sanitize=False` skips markup cleanup but still normalizes quotes.
2. **Collect evidence and resolve people.** `seeds.py` finds `Luca Balestri` after the
   party cue; `protect.py` recognizes `Mario Rossi` as a judge. `merging.py` links
   accepted name observations; `people.py` searches for occurrences, including the
   later `Balestri`. Separately, `detection.py` finds the fiscal code. These are
   proposals, not edits: several rules may propose the same characters.
   The merger retains each name's source and role, including evidence from a short
   name folded into a full one. A short name's role is not automatically applied to
   the full person: it could refer to someone else with the same surname.
3. **Apply policy and resolve overlaps.** `policy.py` keeps the judge's full name
   because this call requested it, and redacts the party and fiscal code. A full-name
   candidate and its `Balestri` token candidate overlap: the full name wins there, while
   the later token remains a separate accepted occurrence of the same person. Resolving
   overlaps before rewriting prevents competing rules from producing partial or nested
   substitutions. The default has no kept roles; the judge is kept only when detected
   as such and the policy requests it.
4. **Allocate and render.** `constraints.py` assigns the party `Nominativo_1` and the
   fiscal code `CF_1`. After any passage-specific review choices, `core.py` applies the
   accepted decisions in one pass:

   ```text
   Il Presidente dott. Mario Rossi; il ricorrente Nominativo_1, C.F. CF_1, ricorre. Nominativo_1 insiste.
   ```

   The same person has the same tag at both occurrences. One rewrite keeps offsets
   stable while decisions are made; it also prevents one replacement from becoming
   input to a later detector.
5. **Verify.** `verification.py` scans the output for things such as remaining structured
   identifiers, known aliases and name-like phrases. A detector proposes text for
   replacement, so its evidence must justify changing the document. Verification only
   raises findings for a reviewer, so its name checks can use broader rules without
   changing the text. For example, an uncued capitalized phrase may be flagged even when
   it was not confidently detected as a person. Structured checks reuse detection
   patterns; they are not independent evidence that those patterns find every format.
   This example returns `passed_checks`: the checks found nothing, not a guarantee of
   anonymity. The scan can raise false alarms and can miss leaks. The
   [verification audit](evaluation/VERIFICATION_AUDIT.md) measures these tradeoffs on
   the evaluation fixtures.

The detailed detection guards and precedence rules are in [Detection and policy
details](DETECTION_RULES.md). They explain, for example, why institutions and judicial
names need special handling and why a partial reviewer literal must not expose the rest
of a structured identifier.

The merger first groups equivalent full names, such as `Luca Balestri` and `BALESTRI
LUCA`. It then folds `Balestri` into a full name only when there is one unambiguous
nearest match. If both `Luca Balestri` and `Anna Balestri` are known, the surname alone
is not assigned to either person. Observations and their recognition sources are internal
evidence; they do not add fields to the public report or saved state.

## Code map

- `core.py`: public `normalize`, `analyze`, `render` and `anonymize` entry points;
  orchestration, single-pass rendering and report assembly. `anonymize` calls
  `render(analyze(...))`.
- `text.py`: normalization; `patterns.py` and bundled resources: reusable patterns and
  vocabulary; `seeds.py` and `protect.py`: person and judicial/citation evidence.
- `merging.py`: link name observations, retaining their source and role; `people.py`:
  propose occurrences of full names and aliases;
  `detection.py`: collect those proposals alongside structured data, places, addresses,
  companies and procedural references. `candidates.py` builds the shared span record.
- `policy.py`: turn proposals into non-overlapping keep/redact decisions. A keep applies
  to a span, not automatically to every use of a surname: a judge and a party may share
  one. Strong conflicting private-role evidence is reported.
- `replay.py` and `constraints.py`: interpret and validate saved state, allocate stable
  IDs and tags, and apply anchored occurrence choices. `verification.py`: review-only
  output checks. `model.py`: the shared records used between stages.
- `batch.py`: independent file processing and optional sidecars. `restore.py`: replace
  known tags in a later text using saved state; it does not run detection.

## Review, state and offsets

`analyze` returns decisions and a state that a reviewer can edit and replay; `render`
rewrites and checks them. The [API specification](API_SPEC.md) describes the public
contract and examples. State holds original names and values and must be protected like
the source. Restoration uses one recorded spelling per tag: the process is therefore
**pseudonymization**, not irreversible anonymization.

A first discovery records a hash of the normalized text. On replay of that same text,
`replay.py` reconstructs the automatic baseline: unchanged discovered rows do not become
new unrestricted literal searches, while explicit changes do. On another revision, or
with state supplied without a discovery hash, saved rows act as matching rules. Passage
choices are located by an anchor; ambiguous or conflicting choices are reported as
unresolved. This distinction lets a reviewer change a label without unexpectedly changing
what is matched.

For example, if the first run discovers `Luca Balestri` after `ricorrente`, passing its
state with a revised text still redacts `Luca Balestri` even if the revised text omits
that cue. The identity and placeholder remain reserved if the name is absent in an
intermediate revision. The matcher and overlap rules still apply to occurrences in the
new text; saved state does not guarantee that every possible spelling will be found.

`Analysis.text`, decisions and replacement spans use normalized-input character offsets;
verification findings use output offsets. A report includes both the decisions and the
state; `mapping` is only a summary of replacements. With `verify=False`, verification is
not run. A warning or residual finding causes `needs_review` when it is run.

Automatic allocation also avoids standard placeholders already in the source, so a new
person does not accidentally reuse an existing `Nominativo_1`. Saved-state placeholders
are honored. Arbitrary custom tags in the source cannot be recognized automatically.

## Design boundaries

- Detectors supply evidence; policy decides which evidence changes output. Private
  companies, for example, can be detected even though the default keeps them. Procedural
  references are kept by default for citability. Stronger structured-PII evidence can
  outrank a conflicting reference.
- The legal pipeline is shared across courts. `profile="query"` skips the long party
  block scan; it is not a separate general-purpose mode. Optional external or model
  mentions add person evidence to the same pipeline.
- Aliases are conservative: an ambiguous shared token is not assigned arbitrarily to
  either person. No name matcher can resolve every ambiguity, and a missed cue or a
  malformed extraction can leave personal data in the output.
- Batch workers do not share identity state. Sidecars and review state can contain
  original PII. Batch outputs use atomic replacement; sidecar-backed resume checks the source, output,
  configuration, engine and report versions before skipping a file.
- The [evaluation benchmarks](evaluation/README.md) measure the current fixtures, not a
  guarantee for unseen documents. Review remains necessary where completeness matters.
