"""Resolve person evidence and propose its document-wide occurrences."""
from __future__ import annotations

from collections import defaultdict

import regex as re

from . import patterns as P, seeds as seeds_mod
from .candidates import make_candidate
from .config import Config
from .labels import role_key
from .model import AMBIGUOUS_ALIAS_SOURCE, Candidate, Entity, person_key
from .policy import PRI_PERSON_FULL, PRI_PERSON_TOKEN


def _token_owners(entities: list[Entity], min_len: int) -> dict[str, list[Entity]]:
    owners: dict[str, list[Entity]] = defaultdict(list)
    for entity in entities:
        for token in seeds_mod.rare_tokens(entity.display, min_len):
            owners[token.casefold()].append(entity)
    return owners


def _propose_people(
    text: str,
    entities: list[Entity],
    cfg: Config,
    out: list[Candidate],
) -> None:
    """Propose full names, unique aliases, and conservative ambiguous aliases."""
    owners = _token_owners(entities, cfg.min_token_len)
    ambiguous = {token for token, values in owners.items() if len(values) > 1}
    for entity in entities:
        source = "+".join(sorted(entity.sources)) or "person"
        judicial = role_key(entity.role) == "giudice"
        for pattern, is_full_name in seeds_mod.variant_patterns(
            entity,
            cfg.min_token_len,
            skip_tokens=ambiguous,
        ):
            if judicial and not is_full_name:
                continue
            priority = PRI_PERSON_FULL if is_full_name else PRI_PERSON_TOKEN
            for match in pattern.finditer(text):
                if judicial and len(match.group().split()) != len(entity.display.split()):
                    continue
                out.append(make_candidate(
                    text,
                    match.start(),
                    match.end(),
                    kind="PERSON",
                    source=source,
                    priority=priority,
                    role=entity.role,
                    full_name=is_full_name,
                    label=entity.role,
                    value=entity.display,
                    reason=("resolved full-name alias" if is_full_name
                            else "unique distinctive alias"),
                ))

    # The form labels separate the name into two spans. Reuse the resolved
    # identity so both fields and ordinary occurrences receive the same tag.
    form_entities = {
        person_key(variant): entity
        for entity in entities if "regex:form_name_fields" in entity.sources
        for variant in entity.variants | {entity.display}
    }
    for match in P.FORM_NAME_FIELDS.finditer(text):
        if P.ORG_SUFFIX_AFTER.match(text, match.end("surname")):
            continue
        entity = form_entities.get(person_key(f'{match.group("given")} {match.group("surname")}'))
        if entity is None:
            continue
        for field in ("given", "surname"):
            out.append(make_candidate(
                text, match.start(field), match.end(field), kind="PERSON",
                source="regex:form_name_fields", priority=PRI_PERSON_FULL,
                role=entity.role, full_name=False, label=entity.role,
                value=entity.display, reason="paired personal name fields",
            ))

    # A surname owned by several detected people must still disappear, but assigning it
    # to one of them would be arbitrary. Use a neutral document-local entity instead.
    for token in sorted(ambiguous):
        pattern = re.compile(
            rf"(?<![\p{{L}}\p{{N}}]){re.escape(token)}(?![\p{{L}}\p{{N}}])",
            re.I,
        )
        for match in pattern.finditer(text):
            out.append(make_candidate(
                text,
                match.start(),
                match.end(),
                kind="PERSON",
                source=AMBIGUOUS_ALIAS_SOURCE,
                priority=PRI_PERSON_TOKEN,
                full_name=False,
                label="Nominativo",
                value=token,
                reason="alias belongs to multiple detected identities",
            ))


#: A salutation right before a first name: "Caro Paolo", unlike "BIANCHI PAOLO", is not
#: the end of someone else's surname-first name.
_SALUTATION_BEFORE = re.compile(
    r"(?<![\p{L}])(?i:car[oa]|carissim[oa]|gentil(?:e|issim[oa])|ciao|dear|hi)[^\S\n]+$")


def _propose_given_names(
    text: str,
    entities: list[Entity],
    cfg: Config,
    out: list[Candidate],
) -> None:
    """Propose the first name alone of a detected person, where it is a common word.

    A rare first name ("Ferruccio") already propagates as a distinctive token. A common
    one ("Paolo", "Luca", "Marcello") does not, so "Caro Paolo," after "Egr. Avv. Paolo
    Gennari", a letter signed "Luca" by "Avv. Luca Veronesi", or "per Rosalba e
    Marcello" after the heirs' list stayed in clear. Conservatively:

    * the name must be a listed first name and belong to exactly one detected person;
    * it is matched case-sensitively, as capitalised, ALL-CAPS or as that person's
      variants spell it ("francesca" in an e-mail);
    * it may not follow a street word or a saint ("Via Paolo Sarpi", "San Paolo"), nor
      sit next to another capitalised name token, which would make it part of someone
      else's full name ("Paolo Rossi", "BIANCHI PAOLO").
    """
    listed = seeds_mod.first_names()
    owners: dict[str, list[Entity]] = defaultdict(list)
    for entity in entities:
        if role_key(entity.role) == "giudice":
            continue
        distinctive = {token.casefold()
                       for token in seeds_mod.rare_tokens(entity.display, cfg.min_token_len)}
        for token in {token.casefold() for token in entity.display.split()}:
            if token in listed and token not in distinctive:
                owners[token].append(entity)

    for name, entities_with_name in sorted(owners.items()):
        if len(entities_with_name) != 1:
            continue
        entity = entities_with_name[0]
        forms = {name.capitalize(), name.upper()} | {
            token for variant in entity.variants for token in variant.split()
            if token.casefold() == name}
        pattern = re.compile(
            r"(?<![\p{L}\p{N}'’])(?:" + "|".join(map(re.escape, sorted(forms))) +
            r")(?![\p{L}\p{N}'’])")
        for match in pattern.finditer(text):
            before = text[max(0, match.start() - 40):match.start()]
            if P.NAMED_PLACE_BEFORE.search(before):
                continue                        # "Via Paolo Sarpi", "San Paolo"
            if re.match(rf"[^\S\n]+{P.NAME_TOKEN}", text[match.end():match.end() + 40]):
                continue                        # "Paolo Rossi"
            if (re.search(rf"{P.NAME_TOKEN}[^\S\n]+$", before)
                    and not _SALUTATION_BEFORE.search(before)):
                continue                        # "BIANCHI PAOLO", but not "Caro Paolo"
            out.append(make_candidate(
                text,
                match.start(),
                match.end(),
                kind="PERSON",
                source="+".join(sorted(entity.sources)) + "+given_name",
                priority=PRI_PERSON_TOKEN,
                role=entity.role,
                full_name=False,
                label=entity.role,
                value=entity.display,
                reason="first name of a detected person",
            ))


def _propose_initials(text: str, cfg: Config, out: list[Candidate]) -> None:
    """Propose the initials some sources write in place of a name ("A.G.").

    `seeds.initials` decides who is a person; here they become candidates like any other
    person, so roles, tags, judges and overlaps go through the same policy. The tag is
    allocated per initials, not per spelling: "A. G." and "A.G." are one person.
    """
    for mention in seeds_mod.initials(text, everywhere=cfg.initials == "all"):
        out.append(make_candidate(
            text,
            mention.start,
            mention.end,
            kind="PERSON",
            source=mention.source,
            priority=PRI_PERSON_FULL,
            role=mention.role,
            label=mention.role,
            value=seeds_mod.initials_key(mention.text),
            reason=("initials behind a person cue, or the same initials again"
                    if mention.source == "regex:initials"
                    else "initials, in a source that writes its parties as initials"),
        ))


