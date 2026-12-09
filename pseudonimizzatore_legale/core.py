"""Source-agnostic pipeline for pseudonimizzatore_legale.

The stages exchange candidates and decisions rather than editing text in sequence:

    normalize → detect → resolve identities → apply policy → render once → verify

Judicial roles are detected alongside private people. They become exact keep decisions
only in late policy, so a judge's surname cannot veto an unrelated party globally.

`anonymize` is `render(analyze(...))`. Case metadata and review decisions enter
the same pipeline through `state=`. Supplied people use the same
name propagation as people detected automatically.

>>> doc = "Il sig. Mario Rossi ricorre. Sentito Zappacosta."
>>> analysis = analyze(doc)
>>> [(row.placeholder, row.aliases, row.spans) for row in analysis.entities]
[('Nominativo_1', ('Mario Rossi',), ((8, 19),))]
>>> state = analysis.state
>>> state["people"].append({"name": "Zappacosta"})
>>> render(analyze(doc, state=state))[0]
'Il sig. Nominativo_1 ricorre. Sentito Nominativo_2.'
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field


from . import patterns as P
from . import protect, seeds as seeds_mod, text as text_mod
from .config import Config
from .constraints import ReviewState
from .detection import collect_candidates
from .model import (
    AMBIGUOUS_ALIAS_SOURCE,
    Decision,
    Entity,
    EntityRecord,
    Mention,
    ResidualFinding,
    Verification,
    person_key,
)
from .policy import (
    apply_person_policy,
    resolve,
)
from .replay import prepare_review
from .verification import verify

REPORT_SCHEMA_VERSION = 4


@dataclass
class Report:
    """Auditable result metadata for one document.

    ``state`` is the record of the run: every person and datum with its decision and
    tag, and the decisions about single passages. Save it to review, replay or
    `restore`. ``mapping`` is a summary for reading, derived from ``decisions``: one
    original value per tag replaced in this text, leaving out a value given two tags.

    Replacement/decision offsets refer to normalized input; residual offsets refer to
    returned output. When ``sanitize`` is true, normalized input differs from raw text.
    ``unresolved`` lists occurrence decisions that could not be located uniquely.
    """

    mapping: dict[str, str] = field(default_factory=dict)
    protected: list[str] = field(default_factory=list)
    replacements: int = 0
    replacement_spans: list[tuple[int, int]] = field(default_factory=list)
    risk: float = 0.0
    schema_version: int = REPORT_SCHEMA_VERSION
    status: str = "not_run"
    residuals: list[ResidualFinding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    entity_records: list[EntityRecord] = field(default_factory=list)
    offset_space: str = "normalized_input"
    residual_offset_space: str = "output"
    unresolved: list[dict] = field(default_factory=list)
    state: dict = field(default_factory=dict)

    @property
    def entities(self) -> int:
        """Number of distinct replacement tags emitted."""
        return len({d.replacement for d in self.decisions if d.replacement is not None})


@dataclass(frozen=True)
class Analysis:
    """Everything decided about one document, before it is rewritten.

    ``text`` is the normalized input, and every offset refers to it. ``entities`` are
    the review-panel rows, one per matched document identity with all its spans.
    """

    text: str
    config: Config
    decisions: tuple[Decision, ...]
    entities: tuple[EntityRecord, ...]
    mapping: dict[str, str]
    expected_aliases: frozenset[str]
    warnings: tuple[str, ...]
    unresolved: tuple[dict, ...] = ()
    dismissed_spans: tuple[tuple[int, int], ...] = ()
    state: dict = field(default_factory=dict)


def _render(
    text: str,
    decisions: list[Decision],
) -> tuple[str, list[tuple[int, int]], list[tuple[int, int]]]:
    """Apply accepted decisions once and return normalized/output audit offsets."""
    parts: list[str] = []
    cursor = 0
    output_length = 0
    replacements: list[tuple[int, int]] = []
    protected_output: list[tuple[int, int]] = []

    for decision in decisions:
        before = text[cursor:decision.start]
        parts.append(before)
        output_length += len(before)
        if decision.action == "keep":
            parts.append(decision.text)
            # A reviewer's keep is a choice, not evidence that the text is public:
            # verification must still see it.
            if decision.source != "user:occurrence":
                protected_output.append(
                    (output_length, output_length + len(decision.text)))
            output_length += len(decision.text)
        else:
            replacement = decision.replacement or "Nominativo"
            parts.append(replacement)
            output_length += len(replacement)
            replacements.append((decision.start, decision.end))
        cursor = decision.end

    tail = text[cursor:]
    parts.append(tail)
    return "".join(parts), replacements, protected_output


def _entity_records(decisions: list[Decision]) -> list[EntityRecord]:
    grouped: dict[str, list[Decision]] = defaultdict(list)
    for decision in decisions:
        if decision.entity_id:
            grouped[decision.entity_id].append(decision)

    records = []
    for entity_id, items in grouped.items():
        first = items[0]
        records.append(EntityRecord(
            entity_id=entity_id,
            kind=first.kind,
            role=first.role,
            action=_resolved_action(items),
            aliases=tuple(sorted({item.text for item in items},
                                 key=lambda alias: (alias.casefold(), alias))),
            sources=tuple(sorted({item.source for item in items})),
            spans=tuple((item.start, item.end) for item in items),
            placeholder=next((item.replacement for item in items if item.replacement), None),
        ))
    return records


def _resolved_action(decisions: list[Decision]) -> str:
    actions = {decision.action for decision in decisions}
    return "mixed" if len(actions) > 1 else decisions[0].action


def _expected_aliases(
    entities: list[Entity],
    decisions: list[Decision],
    cfg: Config,
) -> set[str]:
    redacted = {
        person_key(decision.value or decision.text)
        for decision in decisions
        if decision.action == "redact" and decision.kind == "PERSON"
    }
    aliases: set[str] = set()
    for entity in entities:
        if entity.key not in redacted:
            continue
        for value in entity.variants | {entity.display}:
            aliases.update(seeds_mod.name_orders(value))
        aliases.update(seeds_mod.rare_tokens(entity.display, cfg.min_token_len))
    return aliases


def residual_risk(anonymized: str, report: Report) -> float:
    """Compatibility triage score; prefer the more explicit ``Report.status``."""
    score = 0.0
    if report.residuals:
        score = max(score, 0.7)
    if report.warnings:
        score = max(score, 0.5)
    if (any(P.codice_fiscale_ok(m.group()) for m in P.CODICE_FISCALE.finditer(anonymized))
            or any(not P.public_mailbox(m.group()) for m in P.EMAIL.finditer(anonymized))):
        score = max(score, 0.9)
    return round(score, 3)


def normalize(raw: str, config: Config | None = None) -> str:
    """The text every offset refers to: ``raw`` sanitized (unless disabled), quotes folded.

    Run an external NER on this text, not on ``raw``, so its mentions line up.

    >>> normalize("**Mario** D’Angelo")
    "Mario D'Angelo"
    """
    cfg = config if config is not None else Config()
    text = text_mod.sanitize(raw) if cfg.sanitize else raw
    return text_mod.normalize_quotes(text)


def analyze(
    raw: str,
    config: Config | None = None,
    *,
    state: dict | None = None,
    mentions: tuple[Mention, ...] = (),
) -> Analysis:
    """Detect, resolve and tag one document without rewriting it.

    ``mentions`` are person mentions from a NER run on ``normalize(raw, config)``, one
    more seed source. Supply metadata or a previous report's ``state`` to carry decisions forward.
    """
    cfg = config if config is not None else Config()
    text = normalize(raw, cfg)
    review = ReviewState(state)
    review.reserve_source_tags(text)
    seeds = seeds_mod.collect_seeds(text, cfg, mentions=mentions)
    evidence = protect.collect(text)
    rules, submitted, native = prepare_review(text, cfg, review, seeds, evidence)
    if native is None or submitted:
        native = collect_candidates(text, cfg, seeds, evidence, submitted)
    people, candidates, warnings = native
    if rules:
        review.complete_metadata(people, candidates, cfg)
        candidates = review.bind_person_aliases(candidates, submitted)
    candidates = apply_person_policy(candidates, submitted, cfg)
    if rules:
        candidates += list(review.literal_candidates(text, candidates, people, rules))
    accepted = resolve(candidates, len(text), cfg, warnings=warnings)
    decisions = [review.assign(d, cfg) for d in accepted]
    decisions, dismissed, unresolved = review.apply_occurrences(text, decisions, cfg)
    if unresolved:
        warnings.append("some occurrence decisions could not be applied uniquely")
    if any(d.source == AMBIGUOUS_ALIAS_SOURCE for d in decisions):
        warnings.append("an ambiguous alias could not be attributed to one identity")
    tags_by_value = defaultdict(set)
    for decision in decisions:
        if decision.replacement is not None:
            tags_by_value[decision.value or decision.text].add(decision.replacement)
    mapping = {value: next(iter(tags)) for value, tags in tags_by_value.items() if len(tags) == 1}
    return Analysis(
        text=text,
        config=cfg,
        decisions=tuple(decisions),
        entities=tuple(_entity_records(decisions)),
        mapping=mapping,
        expected_aliases=frozenset(_expected_aliases(people, decisions, cfg)),
        warnings=tuple(warnings),
        unresolved=tuple(unresolved),
        dismissed_spans=tuple(dismissed),
        state=review.content,
    )


def _output_span(start: int, end: int, decisions: tuple[Decision, ...]) -> tuple[int, int] | None:
    """Translate an intact input span past earlier substitutions."""
    shift = 0
    for decision in decisions:
        if decision.start >= end:
            break
        if decision.replacement is not None:
            if decision.end > start:
                return None
            shift += len(decision.replacement) - (decision.end - decision.start)
    return start + shift, end + shift


def render(analysis: Analysis) -> tuple[str, Report]:
    """Apply an analysis's decisions once and verify the result."""
    output, replacement_spans, protected_output = _render(analysis.text, analysis.decisions)
    if analysis.config.verify:
        acknowledged = set(analysis.dismissed_spans)
        acknowledged.update((d.start, d.end) for d in analysis.decisions
                            if d.action == "keep" and d.source == "user:literal")
        verification = verify(
            output,
            protected_spans=protected_output,
            expected_aliases=analysis.expected_aliases,
            replacements=len(replacement_spans),
            warnings=analysis.warnings,
            redact_people=analysis.config.redact_people,
            redact_other_data=analysis.config.redact_other_data,
            dismissed_spans={span for start, end in acknowledged
                             if (span := _output_span(start, end, analysis.decisions)) is not None},
        )
    else:
        verification = Verification(status="not_run", warnings=analysis.warnings)

    protected_names = sorted({
        decision.text
        for decision in analysis.decisions
        if decision.action == "keep" and decision.kind == "PERSON"
    })
    report = Report(
        mapping=dict(analysis.mapping),
        protected=protected_names,
        replacements=len(replacement_spans),
        replacement_spans=replacement_spans,
        status=verification.status,
        residuals=list(verification.residuals),
        warnings=list(verification.warnings),
        decisions=list(analysis.decisions),
        entity_records=list(analysis.entities),
        unresolved=list(analysis.unresolved),
        state=deepcopy(analysis.state),
    )
    report.risk = residual_risk(output, report)
    return output, report


def anonymize(raw: str, config: Config | None = None, *,
              state: dict | None = None, **overrides) -> tuple[str, Report]:
    """Pseudonymize one Italian legal document.

    Returns ``(text, report)``. Policy comes from either a ``Config`` or keyword
    overrides, never both.

    >>> out, report = anonymize("Il sig. Mario Rossi, C.F. RSSMRA80A01H501U, ricorre.")
    >>> "Mario Rossi" in out
    False
    >>> [(row["value"], row["placeholder"]) for row in report.state["data"]]
    [('RSSMRA80A01H501U', 'CF_1')]
    """
    if config is not None and overrides:
        raise TypeError("pass either `config` or keyword overrides, not both")
    cfg = config if config is not None else Config(**overrides)
    return render(analyze(raw, cfg, state=state))
