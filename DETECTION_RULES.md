# Detection and policy details

These are the detailed rules behind the pipeline described in [Architecture](ARCHITECTURE.md).

### 2. Detect evidence

The runtime has a small set of complementary detectors:

- `patterns.py`: structured PII, legal roles, person cues, party blocks, addresses and
  organization/legal-form patterns;
- `protect.py`: exact judicial-role and procedural-number evidence;
- `seeds.py`: private-person seeds from legal context and the weak first-name list, and,
  on request, the initials a source wrote in place of names;
- `ner.py`: optional transformer person mentions.

Phones and payment cards are the structured identifiers read without a cue word. A phone
is ten digits written as phones are (run together, 3+7, 3-3-4, 2-4-4…) or any number with
a `+` country prefix; a card is sixteen digits, run together or in groups of four. Both
stay when an identifier word comes first (`n.`, `cartella`, `voce doganale`, `EUR`…), and a
phone also when it starts with `00`, because tax decisions are full of ten- and
sixteen-digit act, tariff and register numbers and none is a phone or a card. A year list
(`2006-2007-2008-2009`) is no card either. Card-shaped numbers in parentheses after an
identifier cue, or in a list introduced as tax references, are kept as well. A generic
list of cards still goes through card detection.

None of these modules edits text or decides that an identity is globally safe. Private
companies are detected even when the default policy later declines to redact them.

### 3. Resolve document-local people

`SeedSet` validates observations; `PersonMerger` links order-insensitive full identities
and their observed variants. Once a person is established, `variant_patterns` proposes:

- exact and case-insensitive full spellings, whose words are separated by spaces or one line
  break, never a blank line (the end of one paragraph and the start of the next are not a
  name);
- common surname-first/given-name-first rotations;
- bare tokens only when they are long and absent from the legal common-word list.

Strong private-role cues may seed an exact all-common name such as `Antonio De Luca`,
but it contributes no unsafe bare-token propagation. When a token belongs to more than
one detected person, the token is still redacted under a neutral identity instead of
being assigned arbitrarily.

The bundled first-name list covers names registered in Italy and is intentionally used
as weak evidence. One linear token scan proposes only adjacent full names: ordinary
`Given Surname`, or the ALL-CAPS `SURNAME GIVEN` form used in headings. Across a line
break the two tokens must share a case style and the next line must read as the rest of
the name, and a name inside a street, a saint's or a town's (`Viale Pietro
Pietramellara`, `San Giorgio`, `Vittorio Veneto`) is refused. A listed first name alone
is a seed only after a salutation or a kinship cue (`Caro Paolo,`, `il figlio minore
Tommaso`), and folds into the one full name it belongs to. A common first name of a
detected person (`Paolo` of `Paolo Gennari`) is then proposed case-sensitively, only when
one detected person owns it, never after a street word or a saint and never next to
another name token. Legal common words, public institutions and company suffixes remain
guards, and the resulting identity follows the normal alias and late-policy path. The
JSON resource is loaded once on first use; `Config(first_names=False)` turns the scan
off.

Party blocks are read as lists. After an applicant cue (`proposto da`, `ricorso di`) or
a counter-party cue (`nei confronti di`, or `nei confronti` or `contro` ending its line,
as the administrative and civil headings print them), or the civil `vertente tra`, which
names both sides and so gives no side to its names, every name of a list separated by
commas, semicolons or `e` is seeded, not only the first: a mass appeal lists dozens of
applicants after one cue. The cue's preposition may come back before the last name
(`proposto da A e da B`, `nei confronti di A e di B`); a new cue (`e nei confronti di B`)
starts the other side. The list ends at the first item that is not name-shaped, and
institutions inside it are left to the public-body guards. A name followed by
`rappresentato e difeso` is a party as well. Companies and public bodies stand in the
same places, so a hit from these cues is refused when the text continues it into an
organisation: a legal form after it (`… S.r.l.`), or a capitalised word and a
preposition before it (`Comune di …`).

Court text wraps names, so a few anchors read a name across a line break (counsel,
`difeso da`, the codice fiscale's neighbour, the signature block, NER mentions). Past the
break the capture keeps the next line only if it reads as the rest of the name: no
common word unless a listed first name, no heading or role word, no field label after
it. Otherwise `Giudice: avv. Biagio Stomeo⏎Segretario: …` became one person and the
rewrite deleted the label and the break. Lists of counsel or parties may wrap but end at
a blank line, and a phone number stays on its line.

A person named by surname alone is read after a title or a role: `il sig. Malaspina`, `il
geometra Brambillasca` (`TITOLO_SOLO`), `il ricorrente Malaspina` (`PARTY_ROLE_SOLO`), and
`il notaio`, `il perito`, `il teste`, `la socia`, `gli eredi` and the other capacities of a
case (`ROLE_SOLO`). The word after a role is an adjective of it as often as a name
(`l'Amministratore Unico`, `il Curatore Speciale`), so those are refused, and the common-word
guard still refuses `Casa` or `Rigetto`. Two or more capitalised words after a title or role
are a full name, which the patterns above already read. `dott.` and `prof.` are left out of
the surname rule, since judges carry them; the review step reports them instead (step 6).
A surname known only from these cues is hunted in every case but lower case: `il socio
Sanitari` does not take `servizi sanitari` with it, and OCR damage (`bRAMBILLASCA`) is still found.

Some sources have already shortened their parties to initials (`A.G. e S.I.`). With
`initials=True` they are read as names are: only behind a cue (those of `PROPOSTO_DA`,
`NEI_CONFRONTI`, `PARTY_ROLE`, `COUNSEL`, `TITOLO`, `QUALIFICA` and `BIOGRAFICO`, plus the
penal parties), then wherever else the same letters recur in the document. The shape is
two or three capitals with their dots: four letters are a sigla far more often than a
person, and `C.F. L` or `I.A.c.p.` are no initials at all. Exclusions beat evidence: a
sigla of `resources/sigle.json` (`P.Q.M.`, `C.T.U.`, `D.L.`), a reference (`art. 2697 C.C.`,
`D.L. n. 78`, any number before or after), a judicial role right before (`Presidente dott.
N.A.`), an organisation (the `_in_organisation` test: `R.B. s.p.a.`) and a surname in clear
after them (`G.M. Nonno`). A person whose initials are those of a listed sigla stays in
clear: that is the price of never turning `P.Q.M.` into a party. `initials="all"` drops
the cue for a source known to write its parties that way and keeps every exclusion. The
candidates are ordinary person candidates, so judges, overlaps and tags go through the
usual policy; the tag is allocated per initials, so `A. G.` and `A.G.` are one person.

### 4. Apply policy and resolve overlaps

`policy.py` filters candidates using `Config`, then greedily accepts non-overlapping
spans by evidence priority and length:

| Priority | Evidence |
|---:|---|
| 200 | complete expressions supplied in the review state |
| 120 | structured personal data |
| 100 | full person names kept by choice or role policy, and procedural references |
| 40 | cued or letterhead address, birthplace or residence town |
| 35 | private company |
| 30 | full person identity |
| 20 | distinctive or ambiguous person token |

A request to redact a substring of a structured identifier preserves the complete
identifier redaction and raises a review warning. A literal matching the whole
identifier can provide its own label.

Structured PII deliberately outranks kept case identifiers, so a birth date such as
`12/03/1974` cannot survive because a substring resembles a case number.

For company candidates, `companies=False` keeps every company,
`companies="person_named"` accepts only candidates with a conservative family-name
signal, and `companies=True` accepts them all; public-institution guards apply before
this choice. Accepted company spans outrank person
aliases so a surname shared with a partner or shareholder does not leave part of the
company name visible.

With `keep_roles=("giudice",)`, a judge's full name can stay even when a party shares
the surname. The full-name candidates win over the overlapping surname candidates;
the standalone surname is redacted under a neutral tag and flagged for review:

```text
Presidente: ROSSI MARIO       -> Presidente: ROSSI MARIO
ROSSI LUCIA, ricorrente       -> Nominativo_1, ricorrente
La Rossi insiste              -> La Nominativo_2 insiste
```

`alias:ambiguous` is the internal source label for that neutral candidate, not text
searched for in the document. A reviewer can assign a particular occurrence to a
known person. A keep inside a longer confirmed private name yields to the full
redaction and produces a warning.

A European case's name is protected the same way, as part of its citation:
`Scoppola c. Italia` and `C-348/16, Sacko` stay, while a party called Scoppola elsewhere in
the decision is still replaced.

If one complete identity has both judicial and strong private-role evidence, the
privacy-first conflict rule removes its occurrences and emits a warning. A broad party
window alone is not strong enough to revoke an explicit judicial role, because legal
headers can contain prosecutors inside that window.

Judicial names from bench lists and role cues enter the same full-name matcher
as other people. The role remains `giudice` when retention is disabled. A courtesy
title alone does not give a person a judicial or private role. Automatic role
recognition depends on the detector cues. Contract roles in the registry can also
be supplied as metadata.

`keep_case_numbers=False` removes the citation keep decision. Public institutions,
in the plural as well (`le Regioni`, `le Province`), and regions or the parts of their names
(`Alto Adige`, `Friuli`) are rejected as person/company candidates. A place is proposed only in a biographic
slot ("nato a Stia", "residente a Pratovecchio"), or immediately after a private address,
and only if ISTAT lists it as a comune, current or suppressed, or, for a
birthplace, when its country follows in brackets (`nato a Wenzhou (Repubblica Popolare
Cinese)`); a court seat or any other mention of a town is never a candidate.

An address is proposed after a personal cue (residence, domicile, `con studio in`, a
property `sito in`) or as the address line of a letterhead, a signature or an addressee
block. A block that names a public body or a company is theirs and stays, as do a
registered office (`con sede in`), the Avvocatura's domicile, a statutory domicile at the
court, and a property cue right after a public body. A public office's mailbox (an
address on a public administration's domain with no first name in it, such as
`dp.treviso@pce.agenziaentrate.it`) is not personal data and is not proposed either.

### 5. Allocate tags and render once

Each accepted entity gets a document-local ID. A redaction also gets a placeholder.
The state reserves existing IDs and placeholders before allocating new ones. Standard
tags already in the source, such as `Nominativo_1`, are also reserved for automatic
allocation; explicit placeholders in saved state are honored. Arbitrary custom source
tags cannot be recognized reliably and require caller-supplied state. A
placeholder can be any nonempty string. Its prefix is never used to infer a type.
After applying anchored exceptions, `_render` joins untouched slices and final
replacements in one pass.

`Report.state` is the record of a run, and `Report.decisions` the complete list of
substitutions and offsets. `Report.mapping` is only a summary for reading, derived from
the decisions: each original value replaced in this revision with its tag, one entry
per entity. A value given two tags (two individually redacted copies) is left out.

### 6. Verify without rewriting

`verification.py` scans returned output for:

- structured identifiers;
- strong private-role cues;
- known aliases selected for redaction;
- broad 2–4-token capitalized name candidates;
- a capitalised word after a title or trade (`sig.`, `avv.`, `geometra`, `notaio`, `dott.`,
  `prof.`);
- role conflicts;
- long documents with no detections.

Only a person finding wholly contained in an accepted public-role span is exempt.
Structured PII is never suppressed merely because it overlaps a kept span.

The name-shape scan cannot tell a name from a heading, so it drops a phrase only when the
phrase *as a whole* cannot be a person, never because of the words around it: it is made
only of articles, prepositions, titles, roles and heading words (`Il Presidente`, `Sezione
Terza`, `IN NOME DEL POPOLO`, and the headings of tax acts: `AVVISO DI ACCERTAMENTO`,
`CARTELLA DI PAGAMENTO`, `ISTANZA DI ACCERTAMENTO CON ADESIONE`); a legal form follows it,
so it is a company, which stays by default; or it is a comune that does not open with a
first name (`Reggio Calabria`, but not `Alice Castello`). A phrase that opens with a
surname particle and ends in a plain word (`Del Giudice`) is kept, unless that word is the
word of a tax act (`DI IRROGAZIONE DELLE SANZIONI`), and so are the words `giudice` and any
first name. After a title the word of a tax act is still a surname (`avv. Cartella`). On
the 159 evaluation documents these rules remove half of the name-shape findings (653 to
319) and none that sits on an annotated leak.

A word after a title is a name nine times out of ten, and the patterns that replace it may
have refused it: a common word used as a surname (`avv. Casa`), a first name alone. The
review step reports it, unless it is an adjective of a role (`l'Avvocato Generale`) or
something says that a judge is meant, whom a published decision keeps in clear: a judicial role right
before the title, right after the name, or alone on the line above or below; and, for
`dott.`, `dr.` and `prof.`, a word of the name that a kept judge also has. On the 159
evaluation documents it adds four findings, three of them on annotated leaks.

The scan is deliberately broad: on the current evaluation it flags almost every annotated
leaking document, and produces many false review alarms. A document whose only leak is a
bare surname can end with no finding at all. `passed_checks` consequently
means “no bundled heuristic fired,” not “anonymous” or “safe to publish.” Running a
second transformer pass would add cost without independent evidence, so verification
does not do that.

